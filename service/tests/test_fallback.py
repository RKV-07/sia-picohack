"""Fallback: always returns a valid curated scene; picks the nearest one when it can."""
import copy

import pytest

from sia_service import paths
from sia_service.fallback import nearest_template, pick_fallback, similarity
from sia_service.scenes import FixtureError, fallback_envelope, load_fallback_scene
from sia_service.validation import load_manifest, load_schema, validate_scene

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_pick_fallback_with_routed_template_returns_that_template(tid, schema, manifests):
    scene = pick_fallback(tid)
    assert scene["template"] == tid
    assert validate_scene(scene, schema, manifests[tid]) == []


def test_pick_fallback_returns_a_copy_not_the_fixture(fixtures):
    scene = pick_fallback("stack_tower")
    scene["concept"] = "changed"
    assert fixtures["stack_tower"]["concept"] != "changed"


def test_pick_fallback_ignores_unknown_template_and_uses_prompt(schema, manifests):
    scene = pick_fallback("nope", "how does binary search work")
    assert scene["template"] == "halving_hall"
    assert validate_scene(scene, schema, manifests["halving_hall"]) == []


def test_pick_fallback_with_no_input_is_the_default_showcase(scene):
    assert pick_fallback() == scene
    assert pick_fallback(None, None) == scene


def test_pick_fallback_with_empty_prompt_is_the_default_showcase(scene):
    assert pick_fallback(prompt="") == scene
    assert pick_fallback(prompt="   ") == scene


def test_out_of_domain_prompt_still_returns_a_valid_scene(schema, manifests):
    scene = pick_fallback(prompt="best pizza recipe with basil")
    assert scene["template"] in TEMPLATE_IDS
    assert validate_scene(scene, schema, manifests[scene["template"]]) == []


def test_pick_fallback_with_broken_routed_fixture_falls_through(monkeypatch, schema, manifests):
    real_loader = load_fallback_scene

    def broken_for_stack(name=paths.DEFAULT_FIXTURE):
        if name == paths.template_fixture_path("stack_tower").name:
            raise FixtureError("broken")
        return real_loader(name)

    monkeypatch.setattr("sia_service.fallback.load_fallback_scene", broken_for_stack)
    scene = pick_fallback("stack_tower", "binary search")
    assert scene["template"] == "halving_hall"
    assert validate_scene(scene, schema, manifests["halving_hall"]) == []


def test_pick_fallback_raises_only_when_no_fixture_is_readable(monkeypatch):
    def always_broken(name=paths.DEFAULT_FIXTURE):
        raise FixtureError("broken")

    monkeypatch.setattr("sia_service.fallback.load_fallback_scene", always_broken)
    with pytest.raises(FixtureError):
        pick_fallback("stack_tower")


@pytest.mark.parametrize(
    "prompt,expected",
    [
        ("how does recursion work", "stack_tower"),
        ("explain the call stack", "stack_tower"),
        ("how does binary search find a number", "halving_hall"),
        ("binary search in a sorted list", "halving_hall"),
        ("breadth first search over a graph", "room_network"),
        ("BFS visits rooms ring by ring", "room_network"),
    ],
)
def test_nearest_template_matches_prompt_topic(prompt, expected):
    assert nearest_template(prompt) == expected


def test_similarity_is_zero_for_empty_prompt_and_bounded(fixtures, manifests):
    scene, manifest = fixtures["stack_tower"], manifests["stack_tower"]
    assert similarity("", scene, manifest) == 0.0
    score = similarity("recursion stack tower", scene, manifest)
    assert 0.0 < score <= 1.0


def test_fallback_envelope_with_no_args_keeps_issue1_behaviour(scene):
    env = fallback_envelope()
    assert env["scene"] == scene
    assert env["source"] == "fallback"
    assert env["assets"] == {}
    assert env["trace_id"]


def test_fallback_envelope_routes_by_template(fixtures):
    env = fallback_envelope("room_network")
    assert env["scene"] == fixtures["room_network"]
    assert env["source"] == "fallback"
