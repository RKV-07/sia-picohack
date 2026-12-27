"""Asset links (#17): prop slugs + narration resolve into the envelope `assets` map."""
import copy

from sia_service.assets import narration_lines, prop_slugs, resolve_assets
from sia_service.orchestrator import generate_scene
from sia_service.providers.tripo import NullTripo
from sia_service.providers.tts import NullTTS


class FakeTripo:
    def __init__(self, mapping=None, *, fail=False):
        self.mapping = mapping or {}
        self.fail = fail
        self.calls = []

    def resolve(self, slugs):
        self.calls.append(list(slugs))
        if self.fail:
            raise RuntimeError("tripo down")
        return {s: self.mapping[s] for s in slugs if s in self.mapping}


class FakeTTS:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.calls = []

    def synthesize(self, lines):
        self.calls.append(list(lines))
        if self.fail:
            raise RuntimeError("tts down")
        return {f"audio:{i}": f"https://cdn.test/station_{i}.mp3" for i in range(len(lines))}


def _scene(prop=None):
    return {
        "dsl_version": "0",
        "template": "stack_tower",
        "concept": "Recursion: fact(4)",
        "stations": [
            {"anchor": "floor_1", "label": "a", "say": "one", **({"prop": prop} if prop else {})},
            {"anchor": "roof", "label": "b", "say": "two"},
        ],
        "tour": {"seconds": 30, "path": "ascend_then_descend"},
    }


def test_prop_slugs_only_tripo_and_unique():
    scene = _scene("tripo:brass_elevator")
    scene["stations"][1]["prop"] = "tripo:brass_elevator"
    assert prop_slugs(scene) == ["tripo:brass_elevator"]
    scene["stations"][0]["prop"] = "lib:floor_lamp"
    assert prop_slugs(scene) == ["tripo:brass_elevator"]  # station 1 still carries the tripo slug
    scene["stations"][1]["prop"] = "lib:floor_lamp"
    assert prop_slugs(scene) == []
    assert prop_slugs(_scene()) == []


def test_narration_lines_follow_station_order():
    assert narration_lines(_scene()) == ["one", "two"]


def test_null_providers_return_empty_assets():
    assert resolve_assets(_scene("tripo:x")) == {}
    assert resolve_assets(_scene("tripo:x"), tripo=NullTripo(), tts=NullTTS()) == {}


def test_tripo_and_tts_links_land_in_assets():
    tripo = FakeTripo({"tripo:brass_elevator": "https://cdn.test/brass.glb"})
    tts = FakeTTS()
    assets = resolve_assets(_scene("tripo:brass_elevator"), tripo=tripo, tts=tts)
    assert assets == {
        "tripo:brass_elevator": "https://cdn.test/brass.glb",
        "audio:0": "https://cdn.test/station_0.mp3",
        "audio:1": "https://cdn.test/station_1.mp3",
    }
    assert tripo.calls == [["tripo:brass_elevator"]]
    assert tts.calls == [["one", "two"]]


def test_lib_props_are_not_resolved_by_tripo():
    tripo = FakeTripo({"lib:floor_lamp": "https://cdn.test/lamp.glb"})
    assets = resolve_assets(_scene("lib:floor_lamp"), tripo=tripo, tts=FakeTTS())
    assert "lib:floor_lamp" not in assets
    assert tripo.calls == []
    assert "audio:0" in assets


def test_provider_failures_do_not_fail_the_scene():
    assets = resolve_assets(
        _scene("tripo:brass_elevator"), tripo=FakeTripo(fail=True), tts=FakeTTS(fail=True)
    )
    assert assets == {}


def test_partial_tripo_results_are_omitted():
    scene = _scene("tripo:missing")
    assets = resolve_assets(scene, tripo=FakeTripo({}), tts=FakeTTS())
    assert "tripo:missing" not in assets
    assert "audio:0" in assets


def test_generated_scene_envelope_carries_assets(fixtures):
    tripo = FakeTripo({"tripo:brass_elevator": "https://cdn.test/brass.glb"})
    tts = FakeTTS()
    scene = copy.deepcopy(fixtures["stack_tower"])
    scene["stations"][0]["prop"] = "tripo:brass_elevator"
    llm = __import__("sia_service.providers.llm", fromlist=["FakeLLM"]).FakeLLM(
        [{"template": "stack_tower"}, scene]
    )
    env, _ = generate_scene("how does recursion work", llm, tripo=tripo, tts=tts)
    assert env["source"] == "generated"
    assert env["assets"]["tripo:brass_elevator"] == "https://cdn.test/brass.glb"
    assert len([k for k in env["assets"] if k.startswith("audio:")]) == len(env["scene"]["stations"])


def test_fallback_scene_also_gets_audio_links(fixtures):
    env, _ = generate_scene("how does recursion work", None, tts=FakeTTS())
    assert env["source"] == "fallback"
    assert "audio:0" in env["assets"]
    assert len([k for k in env["assets"] if k.startswith("audio:")]) == len(env["scene"]["stations"])


def test_assets_map_is_a_fresh_dict(fixtures):
    env, _ = generate_scene("how does recursion work", None)
    assert env["assets"] == {}
    env["assets"]["x"] = "y"
    env2, _ = generate_scene("how does recursion work", None)
    assert env2["assets"] == {}


def test_asset_resolution_is_counted_in_latency():
    import time

    class SlowTTS:
        def synthesize(self, lines):
            time.sleep(0.05)
            return {f"audio:{i}": f"https://cdn.test/{i}.mp3" for i in range(len(lines))}

    env, trace = generate_scene("how does recursion work", None, tts=SlowTTS())
    assert "audio:0" in env["assets"]
    assert trace.latency_ms >= 40


def test_asset_resolution_stops_at_the_time_budget():
    import time

    class HangingTTS:
        def synthesize(self, lines):
            time.sleep(2)
            return {f"audio:{i}": f"https://cdn.test/{i}.mp3" for i in range(len(lines))}

    started = time.monotonic()
    env, trace = generate_scene("how does recursion work", None, timeout=0.2, tts=HangingTTS())
    elapsed = time.monotonic() - started
    assert env["source"] == "fallback"
    assert env["assets"] == {}
    assert elapsed < 0.6
    assert trace.latency_ms >= 150
