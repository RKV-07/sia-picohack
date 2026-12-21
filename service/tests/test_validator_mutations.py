"""Mutation tests breaking every DSL and template validation rule individually."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from sia_service.templates import TemplateRegistry
from sia_service.validator import SceneValidator


def _base_scene(registry: TemplateRegistry) -> dict[str, Any]:
    return copy.deepcopy(registry.get_default_exemplar("stack_tower"))


def _error_codes(validator: SceneValidator, scene: Any) -> set[str]:
    return {issue.code for issue in validator.validate(scene).errors}


def test_non_object_scene_rejected(validator: SceneValidator) -> None:
    assert "scene_type" in _error_codes(validator, ["not", "an", "object"])


@pytest.mark.parametrize(
    ("mutator", "expected_code"),
    [
        (lambda s: s.__setitem__("dsl_version", "1"), "invalid_dsl_version"),
        (lambda s: s.__setitem__("template", "nonexistent_palace"), "unknown_template"),
        (lambda s: s.__setitem__("concept", "   "), "empty_concept"),
        (lambda s: s.__setitem__("concept", "x" * 81), "concept_too_long"),
        (lambda s: s.__setitem__("extra_field", True), "unknown_field"),
        (lambda s: s.pop("tour"), "missing_field"),
        (lambda s: s.__setitem__("stations", []), "too_few_stations"),
        (
            lambda s: s.__setitem__(
                "stations",
                [
                    {"anchor": f"floor_{i}", "label": f"F{i}", "say": "Step."}
                    for i in range(1, 7)
                ]
                + [{"anchor": "roof", "label": "Roof", "say": "Done."}],
            ),
            "too_many_stations",
        ),
        (lambda s: s["stations"][0].__setitem__("anchor", "basement"), "unknown_anchor"),
        (lambda s: s["stations"][0].__setitem__("anchor", "floor_2"), "duplicate_anchor"),
        (lambda s: s.__setitem__("stations", s["stations"][:-1]), "missing_required_anchor"),
        (lambda s: s["stations"][0].__setitem__("label", ""), "empty_label"),
        (lambda s: s["stations"][0].__setitem__("label", "a" * 41), "label_too_long"),
        (lambda s: s["stations"][0].__setitem__("say", ""), "empty_say"),
        (lambda s: s["stations"][0].__setitem__("say", " ".join(["word"] * 26)), "say_too_long"),
        (lambda s: s["stations"][0].__setitem__("say", "Look at ```code``` here."), "say_contains_markdown"),
        (lambda s: s["stations"][0].__setitem__("say", "- bullet one"), "say_contains_markdown"),
        (lambda s: s["stations"][0].__setitem__("prop", "http:bad_ref"), "invalid_prop_ref"),
        (lambda s: s["stations"][0].__setitem__("prop", "tripo:Bad Case"), "invalid_prop_ref"),
        (lambda s: s["stations"][0].__setitem__("unexpected", 123), "unknown_station_field"),
        (lambda s: s["tour"].__setitem__("seconds", 15), "invalid_tour_seconds"),
        (lambda s: s["tour"].__setitem__("seconds", True), "invalid_tour_seconds"),
        (lambda s: s["tour"].__setitem__("path", "spiral_out"), "invalid_tour_path"),
        (lambda s: s["tour"].__setitem__("fps", 30), "unknown_tour_field"),
    ],
)
def test_rule_mutations_emit_expected_error_code(
    registry: TemplateRegistry,
    validator: SceneValidator,
    mutator: Any,
    expected_code: str,
) -> None:
    scene = _base_scene(registry)
    mutator(scene)
    codes = _error_codes(validator, scene)
    assert expected_code in codes, f"Expected {expected_code}, got {codes}"
