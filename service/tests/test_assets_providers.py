"""Real Tripo/TTS providers with a disk cache: offline showcase, cache keys, failures, /assets."""
import copy

import pytest
from fastapi.testclient import TestClient

import sia_service.main as main
from sia_service import cache
from sia_service.assets import resolve_assets
from sia_service.cache import DiskCache, asset_url, tts_filename, tripo_filename
from sia_service.main import app
from sia_service.providers.tripo import CachedTripoProvider, NullTripo
from sia_service.providers.tts import CachedTTSProvider, NullTTS

client = TestClient(app)


class FakeTripoRemote:
    def __init__(self, data=b"GLB", *, fail=False, missing=()):
        self.data = data
        self.fail = fail
        self.missing = set(missing)
        self.calls = []

    def generate(self, slug):
        self.calls.append(slug)
        if self.fail:
            raise RuntimeError("tripo down")
        if slug in self.missing:
            raise RuntimeError("no model")
        return self.data


class FakeTTSRemote:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.calls = []

    def speak(self, text, voice):
        self.calls.append((text, voice))
        if self.fail:
            raise RuntimeError("tts down")
        return f"MP3:{text}".encode("utf-8")


def test_tripo_filename_is_sanitized():
    assert tripo_filename("tripo:brass_elevator") == "tripo_brass_elevator.glb"
    assert tripo_filename("tripo:../../etc/passwd") == "tripo__etc_passwd.glb"


def test_tts_filename_is_stable_and_voice_sensitive():
    a = tts_filename("alloy", "hello")
    assert a == tts_filename("alloy", "hello")
    assert a.startswith("tts_") and a.endswith(".mp3")
    assert a != tts_filename("nova", "hello")
    assert a != tts_filename("alloy", "hello!")


def test_asset_url_uses_public_base(monkeypatch):
    monkeypatch.setenv("SIA_PUBLIC_BASE_URL", "https://svc.test/")
    assert asset_url("tts_x.mp3") == "https://svc.test/assets/tts_x.mp3"
    monkeypatch.delenv("SIA_PUBLIC_BASE_URL")
    assert asset_url("tts_x.mp3") == "/assets/tts_x.mp3"


def test_cache_dir_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path))
    assert cache.cache_dir() == tmp_path
    monkeypatch.delenv("SIA_CACHE_DIR")
    monkeypatch.setenv("SIA_SHOWCASE_DIR", str(tmp_path / "showcase"))
    assert cache.cache_dir() == tmp_path / "showcase"


def test_disk_cache_miss_then_hit(tmp_path):
    c = DiskCache(tmp_path)
    assert c.get("x.glb") is None
    c.put("x.glb", b"data")
    assert c.get("x.glb") == tmp_path / "x.glb"
    c.put("empty.glb", b"")
    assert c.get("empty.glb") is None  # empty files count as misses


def test_tripo_cache_hit_needs_no_remote(tmp_path):
    c = DiskCache(tmp_path)
    c.put("tripo_brass_elevator.glb", b"GLB")
    provider = CachedTripoProvider(cache=c, remote=None)
    assert provider.resolve(["tripo:brass_elevator"]) == {
        "tripo:brass_elevator": asset_url("tripo_brass_elevator.glb")
    }


def test_tripo_miss_calls_remote_and_caches(tmp_path):
    c = DiskCache(tmp_path)
    remote = FakeTripoRemote(b"GLB")
    provider = CachedTripoProvider(cache=c, remote=remote)
    out = provider.resolve(["tripo:brass_elevator"])
    assert out == {"tripo:brass_elevator": asset_url("tripo_brass_elevator.glb")}
    assert remote.calls == ["tripo:brass_elevator"]
    assert (tmp_path / "tripo_brass_elevator.glb").read_bytes() == b"GLB"
    # second call is a cache hit: no remote call
    assert provider.resolve(["tripo:brass_elevator"]) == out
    assert remote.calls == ["tripo:brass_elevator"]


def test_tripo_remote_failure_is_omitted(tmp_path):
    provider = CachedTripoProvider(cache=DiskCache(tmp_path), remote=FakeTripoRemote(fail=True))
    assert provider.resolve(["tripo:x"]) == {}


def test_tripo_without_remote_and_without_cache_returns_empty(tmp_path):
    assert CachedTripoProvider(cache=DiskCache(tmp_path), remote=None).resolve(["tripo:x"]) == {}


def test_tts_cache_hit_needs_no_remote(tmp_path):
    c = DiskCache(tmp_path)
    filename = tts_filename("alloy", "hello")
    c.put(filename, b"MP3")
    provider = CachedTTSProvider(cache=c, remote=None, voice="alloy")
    assert provider.synthesize(["hello", "hello"]) == {
        "audio:0": asset_url(filename),
        "audio:1": asset_url(filename),
    }


def test_tts_miss_calls_remote_once_per_distinct_line(tmp_path):
    c = DiskCache(tmp_path)
    remote = FakeTTSRemote()
    provider = CachedTTSProvider(cache=c, remote=remote, voice="alloy")
    out = provider.synthesize(["hello", "world"])
    assert set(out) == {"audio:0", "audio:1"}
    assert remote.calls == [("hello", "alloy"), ("world", "alloy")]
    assert (tmp_path / tts_filename("alloy", "hello")).read_bytes() == b"MP3:hello"


def test_tts_remote_failure_is_omitted(tmp_path):
    provider = CachedTTSProvider(cache=DiskCache(tmp_path), remote=FakeTTSRemote(fail=True), voice="alloy")
    assert provider.synthesize(["hello"]) == {}


def test_tts_skips_blank_lines(tmp_path):
    provider = CachedTTSProvider(cache=DiskCache(tmp_path), remote=FakeTTSRemote(fail=True), voice="alloy")
    assert provider.synthesize(["  ", "ok"]) == {}


def test_resolve_assets_works_offline_from_cache(tmp_path):
    c = DiskCache(tmp_path)
    c.put("tripo_brass_elevator.glb", b"GLB")
    scene = {
        "stations": [
            {"anchor": "a", "label": "l", "say": "one", "prop": "tripo:brass_elevator"},
            {"anchor": "b", "label": "l", "say": "two"},
        ]
    }
    assets = resolve_assets(
        scene,
        tripo=CachedTripoProvider(cache=c, remote=None),
        tts=CachedTTSProvider(cache=c, remote=None, voice="alloy"),
    )
    assert assets == {"tripo:brass_elevator": asset_url("tripo_brass_elevator.glb")}


def test_null_providers_still_empty():
    assert NullTripo().resolve(["x"]) == {}
    assert NullTTS().synthesize(["x"]) == {}


# --- /assets endpoint -------------------------------------------------------------------------

@pytest.fixture()
def showcase_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path))
    (tmp_path / "tts_demo.mp3").write_bytes(b"MP3DATA")
    return tmp_path


def test_get_asset_serves_cached_file(showcase_cache):
    r = client.get("/assets/tts_demo.mp3")
    assert r.status_code == 200
    assert r.content == b"MP3DATA"


def test_get_asset_404_for_missing_and_traversal(showcase_cache):
    assert client.get("/assets/missing.glb").status_code == 404
    assert client.get("/assets/..%2F..%2Fpyproject.toml").status_code == 404
    assert client.get("/assets/.env").status_code == 404


def test_request_path_uses_cache_only_providers_even_with_keys(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("TTS_API_KEY", "k")
    monkeypatch.setenv("TRIPO_API_KEY", "k")
    main.set_asset_providers(None, None)
    tripo, tts = main._assets()
    assert tripo.remote is None
    assert tts.remote is None


def test_build_showcase_providers_can_generate_when_keys_exist(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("TTS_API_KEY", "k")
    monkeypatch.setenv("TRIPO_API_KEY", "k")
    assert CachedTripoProvider.from_env().remote is not None
    assert CachedTTSProvider.from_env().remote is not None


def test_post_scenes_uses_cached_audio_when_available(showcase_cache, fixtures, monkeypatch):
    scene = copy.deepcopy(fixtures["stack_tower"])
    filename = tts_filename("alloy", scene["stations"][0]["say"])
    (showcase_cache / filename).write_bytes(b"MP3")
    main.set_llm_provider(None)
    main.set_asset_providers(None, None)  # reset to real cached providers
    monkeypatch.delenv("TTS_API_KEY", raising=False)
    monkeypatch.delenv("TRIPO_API_KEY", raising=False)
    monkeypatch.delenv("TTS_VOICE", raising=False)
    body = client.post("/scenes", json={"prompt": "explain recursion"}).json()
    assert body["assets"]["audio:0"] == "/assets/" + filename
