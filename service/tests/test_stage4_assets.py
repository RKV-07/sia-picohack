"""Stage 4 cache and resolver, with fake providers: no network, no keys."""
import copy
import json
import os
from pathlib import Path

import pytest

from sia_service.stage4 import AssetCache, audio_key, lookup_assets, prepare_assets
from sia_service.stage4.__main__ import main

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = sorted((ROOT / "fixtures").glob("*.json"))
BASE = "http://service.test"


class FakeProps:
    def __init__(self, fail=()):
        self.calls, self.fail = [], fail

    def generate_prop(self, slug):
        self.calls.append(slug)
        if slug in self.fail:
            raise TimeoutError("quota")
        return f"glb:{slug}".encode()


class FakeVoices:
    def __init__(self, data=None):
        self.calls, self.data = [], data

    def synthesize(self, text, voice):
        self.calls.append((text, voice))
        return f"mp3:{voice}:{text}".encode() if self.data is None else self.data


@pytest.fixture()
def cache(tmp_path):
    return AssetCache(tmp_path / "assets")


@pytest.fixture()
def prop_scene(scene):
    scene = copy.deepcopy(scene)
    for station, prop in zip(scene["stations"], ["tripo:Lift", "lib:crate", "tripo:Lift", "tripo:bell"]):
        station["prop"] = prop
    return scene


def test_empty_cache_gives_empty_map(prop_scene, cache):
    assert lookup_assets(prop_scene, cache, BASE) == {}
    assert not cache.root.exists()  # a lookup writes nothing


def test_prepare_fills_documented_keys(prop_scene, cache):
    props, voices = FakeProps(), FakeVoices()
    assets = prepare_assets(prop_scene, props, voices, cache, BASE + "/", "v")
    assert set(assets) == {"tripo:Lift", "tripo:bell", "audio:0", "audio:1", "audio:2", "audio:3"}
    assert assets["tripo:Lift"] == f"{BASE}/assets/props/lift.glb"
    assert props.calls == ["lift", "bell"]  # repeated prop generated once, lib: never
    assert lookup_assets(prop_scene, cache, BASE, "v") == assets


def test_second_run_makes_no_provider_calls(prop_scene, cache):
    first = prepare_assets(prop_scene, FakeProps(), FakeVoices(), cache, BASE)
    props, voices = FakeProps(), FakeVoices()
    assert prepare_assets(prop_scene, props, voices, cache, BASE) == first
    assert props.calls == [] and voices.calls == []


def test_repeated_line_is_generated_once(scene, cache):
    scene["stations"][1]["say"] = "  " + scene["stations"][0]["say"].replace(" ", "  ")
    voices = FakeVoices()
    assets = prepare_assets(scene, None, voices, cache, BASE)
    assert len(voices.calls) == 3
    assert assets["audio:0"] == assets["audio:1"]


def test_failed_provider_drops_only_its_asset(prop_scene, cache):
    props = FakeProps(fail={"lift"})
    assets = prepare_assets(prop_scene, props, FakeVoices(), cache, BASE)
    assert "tripo:Lift" not in assets
    assert {"tripo:bell", "audio:0", "audio:3"} <= set(assets)
    assert props.calls == ["lift", "bell"]


def test_empty_result_is_not_cached(scene, cache):
    assert prepare_assets(scene, None, FakeVoices(data=b""), cache, BASE) == {}


def test_empty_file_counts_as_missing(cache):
    path = cache.prop_path("lift")
    path.parent.mkdir(parents=True)
    path.touch()
    assert not cache.has(path)


def test_changing_voice_never_reuses_a_clip(scene, cache):
    prepare_assets(scene, None, FakeVoices(), cache, BASE, "AbC")
    assert lookup_assets(scene, cache, BASE, "abc") == {}


def test_audio_key_separates_voice_from_text():
    assert audio_key("a", "b c") == audio_key("a", " b\n c ")
    assert audio_key("a", "b c") != audio_key("a b", "c")


def test_interrupted_write_leaves_nothing_behind(cache, monkeypatch):
    path = cache.prop_path("lift")

    def broken(*_):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", broken)
    with pytest.raises(OSError):
        cache.write(path, b"data")
    assert list(path.parent.iterdir()) == []


@pytest.mark.parametrize("name", ["", "../x", "a/b", "a.b", "lift\n"])
def test_unsafe_names_are_rejected(cache, name):
    with pytest.raises(ValueError):
        cache.prop_path(name)


def test_unsafe_prop_does_not_break_the_scene(scene, cache):
    scene["stations"][0]["prop"] = "tripo:lift\n"
    assets = prepare_assets(scene, FakeProps(), FakeVoices(), cache, BASE)
    assert set(assets) == {"audio:0", "audio:1", "audio:2", "audio:3"}


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_every_fixture_resolves(path, cache):
    scene = json.loads(path.read_text(encoding="utf-8"))
    assets = prepare_assets(scene, FakeProps(), FakeVoices(), cache, BASE)
    wanted = {f"audio:{i}" for i in range(len(scene["stations"]))}
    wanted |= {s["prop"] for s in scene["stations"] if s.get("prop", "").startswith("tripo:")}
    assert set(assets) == wanted


def test_settings_come_from_the_environment(scene, tmp_path, monkeypatch):
    monkeypatch.setenv("SIA_ASSET_CACHE_DIR", str(tmp_path / "c"))
    monkeypatch.setenv("SIA_PUBLIC_BASE_URL", "http://10.0.0.5:9000")
    monkeypatch.setenv("SIA_TTS_VOICE", "nova")
    voices = FakeVoices()
    assets = prepare_assets(scene, None, voices)
    assert assets["audio:0"].startswith("http://10.0.0.5:9000/assets/audio/")
    assert {voice for _, voice in voices.calls} == {"nova"}
    assert len(list((tmp_path / "c" / "audio").iterdir())) == 4


def test_status_command(scene, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SIA_ASSET_CACHE_DIR", str(tmp_path))
    assert main(["status", str(FIXTURES[0])]) == 1
    assert "missing  audio:0" in capsys.readouterr().out
    prepare_assets(json.loads(FIXTURES[0].read_text(encoding="utf-8")), FakeProps(), FakeVoices())
    assert main(["status", str(FIXTURES[0])]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    with pytest.raises(SystemExit):
        main(["status", str(bad)])
