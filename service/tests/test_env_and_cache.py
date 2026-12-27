"""Settings from ``.env`` and asset cache writes (issue #23)."""
import importlib.util
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sia_service import main
from sia_service.cache import DiskCache, tripo_filename, tts_filename
from sia_service.providers import llm
from sia_service.providers.tripo import CachedTripoProvider
from sia_service.providers.tts import CachedTTSProvider

SHOWCASE_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_showcase.py"
UNREADABLE = {
    "utf16": "PLANNER_MODEL=m\n".encode("utf-16"),
    "latin1": b"# caf\xe9\nPLANNER_MODEL=m\n",
}


@pytest.fixture()
def dotenv(monkeypatch, tmp_path):
    """Write ``service/.env``; undo whatever loading it adds to the environment."""
    before = dict(os.environ)
    monkeypatch.setattr(llm, "_SERVICE_DIR", tmp_path)
    monkeypatch.setattr(main, "_llm_provider", None)
    monkeypatch.setattr(main, "_llm_configured", False)

    def write(content):
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        (tmp_path / ".env").write_bytes(data)

    yield write
    for name in set(os.environ) - set(before):
        del os.environ[name]


def _post():
    client = TestClient(main.app, raise_server_exceptions=False)
    return client.post("/scenes", json={"prompt": "how does recursion work"})


def test_first_request_uses_asset_settings_from_dotenv(dotenv, tmp_path, scene):
    cache = DiskCache(tmp_path / "cache")
    for station in scene["stations"]:
        cache.put(tts_filename("nova", station["say"]), b"mp3")
    dotenv(f"SIA_CACHE_DIR={cache.root}\nTTS_VOICE=nova\n")
    assert len(_post().json()["assets"]) == len(scene["stations"])


@pytest.mark.parametrize("name", UNREADABLE)
def test_unreadable_dotenv_does_not_break_requests(name, dotenv):
    dotenv(UNREADABLE[name])
    assert _post().status_code == 200


def test_dotenv_skips_a_value_with_nul_and_keeps_the_rest(dotenv):
    dotenv(b"TTS_MODEL=a\0b\nTTS_VOICE=nova\n")
    llm.load_env()
    assert "TTS_MODEL" not in os.environ
    assert os.environ["TTS_VOICE"] == "nova"


def test_dotenv_with_a_byte_order_mark(dotenv):
    dotenv(b"\xef\xbb\xbfTTS_VOICE=nova\n")
    llm.load_env()
    assert os.environ["TTS_VOICE"] == "nova"


def test_build_showcase_reads_keys_from_dotenv(dotenv, tmp_path, monkeypatch):
    dotenv(f"TTS_API_KEY=k\nSIA_CACHE_DIR={tmp_path / 'cache'}\n")
    monkeypatch.setattr("sia_service.providers.tts.TTSRemote.speak", lambda self, text, voice: b"mp3")
    spec = importlib.util.spec_from_file_location("build_showcase", SHOWCASE_SCRIPT)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    result, missing = script.build_showcase()
    assert missing == 0
    assert result and all("audio:0" in assets for assets in result.values())


class _Remote:
    def speak(self, text, voice):
        return b"mp3"

    def generate(self, slug):
        return b"glb"


class _OneFailedWrite(DiskCache):
    def __init__(self, root, bad):
        super().__init__(root)
        self.bad = bad

    def put(self, filename, data):
        if filename == self.bad:
            raise OSError(28, "No space left on device")
        return super().put(filename, data)


def test_one_failed_write_loses_only_that_clip(tmp_path):
    cache = _OneFailedWrite(tmp_path, tts_filename("alloy", "b"))
    clips = CachedTTSProvider(cache=cache, remote=_Remote(), voice="alloy").synthesize(["a", "b", "c"])
    assert set(clips) == {"audio:0", "audio:2"}


def test_one_failed_write_loses_only_that_prop(tmp_path):
    cache = _OneFailedWrite(tmp_path, tripo_filename("tripo:b"))
    props = CachedTripoProvider(cache=cache, remote=_Remote()).resolve(["tripo:a", "tripo:b", "tripo:c"])
    assert set(props) == {"tripo:a", "tripo:c"}


def test_interrupted_write_is_not_a_cache_hit(tmp_path, monkeypatch):
    cache = DiskCache(tmp_path / "cache")
    write_bytes = Path.write_bytes

    def interrupted(self, data):
        write_bytes(self, data[:2])
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_bytes", interrupted)
    with pytest.raises(OSError):
        cache.put("a.mp3", b"abcdef")
    assert cache.get("a.mp3") is None
    assert list(cache.root.iterdir()) == []
