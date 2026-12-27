"""All W2 templates: manifest self-consistency, gold fixtures, and every rule on every template."""
import copy
import re

import pytest

from sia_service import paths
from sia_service.scenes import template_fallback_scene
from sia_service.validation import available_templates, validate_scene

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")


def test_all_w2_templates_have_manifests_and_fixtures():
    assert set(available_templates()) == set(TEMPLATE_IDS)
    for tid in TEMPLATE_IDS:
        assert paths.manifest_path(tid).is_file(), tid
        assert paths.template_fixture_path(tid).is_file(), tid
        assert paths.template_fixture_path(tid).name in {
            p.name for p in paths.fixtures_dir().glob("*.json")
        }


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_manifest_is_internally_consistent(tid, manifests, schema):
    m = manifests[tid]
    anchors = m["anchors"]
    defs = m["anchor_definitions"]
    assert m["id"] == tid
    assert m["dsl_version"] == "0"
    assert m["id"] in schema["properties"]["template"]["enum"]
    assert len(anchors) == len(set(anchors))
    assert set(defs) == set(anchors)
    assert set(m["required_anchors"]) <= set(anchors)
    assert set(m["tour_paths"]) == set(m["tour_path_definitions"])
    assert 1 <= m["max_stations"] <= len(anchors)
    assert m["max_stations"] <= schema["properties"]["stations"]["maxItems"]
    assert sorted(d["order"] for d in defs.values()) == list(range(1, len(anchors) + 1))
    for name, d in defs.items():
        assert len(d["position"]) == 3 and len(d["size"]) == 3, name
        assert all(s > 0 for s in d["size"]), name
        assert d["kind"] in {"floor", "roof", "door", "room"}, name


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_manifest_patterns_match_schema(tid, manifests, schema):
    m = manifests[tid]
    anchor_pattern = schema["$defs"]["station"]["properties"]["anchor"]["pattern"]
    path_pattern = schema["$defs"]["tour"]["properties"]["path"]["pattern"]
    assert all(re.search(anchor_pattern, a) for a in m["anchors"])
    assert all(re.search(path_pattern, p) for p in m["tour_paths"])


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_fixture_passes_schema_and_manifest(tid, fixtures, manifests, schema):
    scene = fixtures[tid]
    assert scene["template"] == tid
    assert validate_scene(scene, schema, manifests[tid]) == []


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_fixture_stations_follow_manifest_order(tid, fixtures, manifests):
    order = [manifests[tid]["anchor_definitions"][s["anchor"]]["order"] for s in fixtures[tid]["stations"]]
    assert order == sorted(order)


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_fixture_text_limits_by_code_point_and_unicode_words(tid, fixtures):
    for s in fixtures[tid]["stations"]:
        assert len(s["label"]) <= 40
        assert len(s["say"].split()) <= 25
        assert "`" not in s["say"]


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_template_fallback_returns_valid_scene(tid, schema, manifests):
    scene = template_fallback_scene(tid)
    assert scene["template"] == tid
    assert validate_scene(scene, schema, manifests[tid]) == []


def test_unknown_template_falls_back_to_default(scene):
    assert template_fallback_scene("nope") == scene
    assert template_fallback_scene(None) == scene


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_template_rules_reject_broken_scenes(tid, fixtures, manifests, schema):
    scene = fixtures[tid]
    manifest = manifests[tid]
    required = manifest["required_anchors"][0]

    def broken(fn):
        bad = copy.deepcopy(scene)
        fn(bad)
        return bad

    cases = {
        "unknown_anchor": lambda s: s["stations"][0].update(anchor="nowhere"),
        "duplicate_anchor": lambda s: s["stations"][1].update(anchor=s["stations"][0]["anchor"]),
        "missing_required": lambda s: s.update(
            stations=[x for x in s["stations"] if x["anchor"] != required]
        ),
        "unknown_tour_path": lambda s: s["tour"].update(path="spiral"),
        "wrong_template": lambda s: s.update(template="stack_tower" if tid != "stack_tower" else "halving_hall"),
    }
    for name, fn in cases.items():
        assert validate_scene(broken(fn), schema, manifest), (tid, name)
