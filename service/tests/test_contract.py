import copy

import pytest
from jsonschema import Draft202012Validator

from sia_service.validation import schema_errors, validate_scene


def test_schema_is_valid_json_schema(schema):
    Draft202012Validator.check_schema(schema)


def test_fixture_passes_schema_and_manifest(scene, schema, manifest):
    assert validate_scene(scene, schema, manifest) == []


def test_fixture_has_four_stations_with_manifest_anchors(scene, manifest):
    anchors = [s["anchor"] for s in scene["stations"]]
    assert len(anchors) == 4 and len(set(anchors)) == 4
    assert set(anchors) <= set(manifest["anchors"])
    assert set(manifest["required_anchors"]) <= set(anchors)
    assert set(manifest["anchors"]) == set(manifest["anchor_definitions"])


def test_manifest_template_is_in_schema_enum(manifest, schema):
    assert manifest["id"] in schema["properties"]["template"]["enum"]


def _mut(fn):
    def apply(scene):
        broken = copy.deepcopy(scene)
        fn(broken)
        return broken
    return apply


BROKEN_SCHEMA = {
    "missing_tour": _mut(lambda s: s.pop("tour")),
    "bad_version": _mut(lambda s: s.update(dsl_version="1")),
    "unknown_template": _mut(lambda s: s.update(template="nope")),
    "extra_field": _mut(lambda s: s.update(params={})),
    "no_stations": _mut(lambda s: s.update(stations=[])),
    "seven_stations": _mut(lambda s: s.update(stations=[s["stations"][0]] * 7)),
    "label_41_chars": _mut(lambda s: s["stations"][0].update(label="x" * 41)),
    "say_26_words": _mut(lambda s: s["stations"][0].update(say=" ".join(["word"] * 26))),
    "say_has_code_fence": _mut(lambda s: s["stations"][0].update(say="use ```code``` here")),
    "bad_prop_prefix": _mut(lambda s: s["stations"][0].update(prop="http:evil")),
    "tour_not_30": _mut(lambda s: s["tour"].update(seconds=45)),
    "missing_say": _mut(lambda s: s["stations"][1].pop("say")),
}


@pytest.mark.parametrize("name", BROKEN_SCHEMA)
def test_broken_scene_fails_schema(name, scene, schema):
    assert schema_errors(BROKEN_SCHEMA[name](scene), schema)


def test_boundary_values_are_accepted(scene, schema, manifest):
    ok = copy.deepcopy(scene)
    ok["stations"][0]["label"] = "x" * 40
    ok["stations"][0]["say"] = " ".join(["word"] * 25)
    ok["stations"][0]["prop"] = "lib:brass_elevator"
    ok["stations"][1]["prop"] = "tripo:brass_elevator"
    assert validate_scene(ok, schema, manifest) == []


BROKEN_TEMPLATE = {
    "unknown_anchor": _mut(lambda s: s["stations"][0].update(anchor="floor_9")),
    "duplicate_anchor": _mut(lambda s: s["stations"][1].update(anchor="floor_1")),
    "missing_roof": _mut(lambda s: s["stations"].pop()),
    "unknown_tour_path": _mut(lambda s: s["tour"].update(path="spiral")),
    "wrong_template": _mut(lambda s: s.update(template="halving_hall")),
}


@pytest.mark.parametrize("name", BROKEN_TEMPLATE)
def test_broken_scene_fails_template_rules(name, scene, schema, manifest):
    assert validate_scene(BROKEN_TEMPLATE[name](scene), schema, manifest)
