"""Structured validator: every rule from docs/architecture/validator.md, one mutation per rule."""
import copy

import pytest

from sia_service.validator import ValidationError, validate

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")


def _mut(scene, fn):
    broken = copy.deepcopy(scene)
    fn(broken)
    return broken


def _codes(errors):
    return {e.code for e in errors}


@pytest.fixture()
def stack_scene(fixtures):
    return fixtures["stack_tower"]


@pytest.fixture()
def stack_manifest(manifests):
    return manifests["stack_tower"]


# --- schema rules ------------------------------------------------------------------------------

SCHEMA_CASES = {
    "missing_field": (lambda s: s.pop("tour"), "missing_field"),
    "missing_say": (lambda s: s["stations"][1].pop("say"), "missing_field"),
    "unknown_field": (lambda s: s.update(params={}), "unknown_field"),
    "bad_version": (lambda s: s.update(dsl_version="1"), "invalid_const"),
    "unknown_template": (lambda s: s.update(template="nope"), "invalid_enum"),
    "no_stations": (lambda s: s.update(stations=[]), "no_stations"),
    "seven_stations": (lambda s: s.update(stations=[s["stations"][0]] * 7), "too_many_stations"),
    "label_41_chars": (lambda s: s["stations"][0].update(label="x" * 41), "label_too_long"),
    "say_26_words": (lambda s: s["stations"][0].update(say=" ".join(["word"] * 26)), "say_too_many_words"),
    "say_backtick": (lambda s: s["stations"][0].update(say="use ```code``` here"), "markdown_in_say"),
    "bad_prop_prefix": (lambda s: s["stations"][0].update(prop="http:evil"), "invalid_prop"),
    "bad_anchor_pattern": (lambda s: s["stations"][1].update(anchor="Floor_2"), "invalid_anchor"),
    "bad_tour_path_pattern": (lambda s: s["tour"].update(path="Spiral!"), "invalid_tour_path"),
    "tour_not_30": (lambda s: s["tour"].update(seconds=45), "invalid_const"),
    "concept_blank": (lambda s: s.update(concept="   "), "empty_text"),
    "stations_wrong_type": (lambda s: s.update(stations={}), "invalid_type"),
}


@pytest.mark.parametrize("name", SCHEMA_CASES)
def test_schema_mutations_fail_with_the_right_code(name, stack_scene, schema, stack_manifest):
    mutate, expected = SCHEMA_CASES[name]
    errors = validate(_mut(stack_scene, mutate), schema, stack_manifest)
    assert expected in _codes(errors), [str(e) for e in errors]


# --- template rules ----------------------------------------------------------------------------

TEMPLATE_CASES = {
    "unknown_anchor": (lambda s: s["stations"][0].update(anchor="floor_9"), "unknown_anchor"),
    "duplicate_anchor": (lambda s: s["stations"][1].update(anchor="floor_1"), "duplicate_anchor"),
    "missing_roof": (lambda s: s["stations"].pop(), "missing_required_anchor"),
    "unknown_tour_path": (lambda s: s["tour"].update(path="spiral"), "unknown_tour_path"),
    "wrong_template": (lambda s: s.update(template="halving_hall"), "wrong_template"),
}


@pytest.mark.parametrize("name", TEMPLATE_CASES)
def test_template_mutations_fail_with_the_right_code(name, stack_scene, schema, stack_manifest):
    mutate, expected = TEMPLATE_CASES[name]
    errors = validate(_mut(stack_scene, mutate), schema, stack_manifest)
    assert expected in _codes(errors), [str(e) for e in errors]


# --- content checks ----------------------------------------------------------------------------

CONTENT_CASES = {
    "empty_say": (lambda s: s["stations"][0].update(say="   "), "empty_text"),
    "empty_label": (lambda s: s["stations"][0].update(label="   "), "empty_text"),
    "markdown_bold": (lambda s: s["stations"][0].update(say="this is **bold** text"), "markdown_in_say"),
    "markdown_heading": (lambda s: s["stations"][0].update(say="# heading here"), "markdown_in_say"),
    "markdown_link": (lambda s: s["stations"][0].update(say="see [docs](http://x)"), "markdown_in_say"),
    "non_english_say": (lambda s: s["stations"][0].update(say="递归 adds a floor"), "non_english_text"),
    "non_english_label": (lambda s: s["stations"][0].update(label="Rekursion 递归"), "non_english_text"),
    "non_english_concept": (lambda s: s.update(concept="Recursion рекурсия"), "non_english_text"),
}


@pytest.mark.parametrize("name", CONTENT_CASES)
def test_content_mutations_fail_with_the_right_code(name, stack_scene, schema, stack_manifest):
    mutate, expected = CONTENT_CASES[name]
    errors = validate(_mut(stack_scene, mutate), schema, stack_manifest)
    assert expected in _codes(errors), [str(e) for e in errors]


# --- error shape & baseline ---------------------------------------------------------------------

def test_errors_are_structured(stack_scene, schema, stack_manifest):
    errors = validate(
        _mut(stack_scene, lambda s: s["stations"][0].update(say=" ".join(["w"] * 26))),
        schema,
        stack_manifest,
    )
    assert errors and all(isinstance(e, ValidationError) for e in errors)
    err = errors[0]
    assert err.code == "say_too_many_words"
    assert err.path == "stations/0/say"
    assert err.to_dict() == {"code": err.code, "path": err.path, "message": err.message}
    assert err.message


def test_errors_report_the_station_index(stack_scene, schema, stack_manifest):
    errors = validate(_mut(stack_scene, lambda s: s["stations"][2].update(label="x" * 41)), schema, stack_manifest)
    assert any(e.code == "label_too_long" and e.path == "stations/2/label" for e in errors)


def test_errors_report_the_missing_field_path(stack_scene, schema, stack_manifest):
    errors = validate(_mut(stack_scene, lambda s: s.pop("tour")), schema, stack_manifest)
    assert any(e.code == "missing_field" and e.path == "tour" for e in errors)


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_every_fixture_passes_with_no_errors(tid, fixtures, manifests, schema):
    assert validate(fixtures[tid], schema, manifests[tid]) == []


def test_valid_boundary_values_pass(stack_scene, schema, stack_manifest):
    ok = _mut(
        stack_scene,
        lambda s: (
            s["stations"][0].update(label="x" * 40, say=" ".join(["word"] * 25), prop="lib:brass_elevator"),
            s["stations"][1].update(prop="tripo:brass_elevator"),
        ),
    )
    assert validate(ok, schema, stack_manifest) == []


def test_non_ascii_punctuation_and_numbers_are_fine(stack_scene, schema, stack_manifest):
    ok = _mut(
        stack_scene,
        lambda s: s["stations"][0].update(say="fact(4) returns 24 — easy, right? yes…"),
    )
    assert validate(ok, schema, stack_manifest) == []


@pytest.mark.parametrize("prop", ["lib:floor_lamp\n", "tripo:lift\n"])
def test_prop_with_trailing_newline_is_rejected(prop, stack_scene, schema, stack_manifest):
    """Python's `$` allows a final newline; the Kotlin loader's full match does not."""
    broken = _mut(stack_scene, lambda s: s["stations"][1].update(prop=prop))
    errors = validate(broken, schema, stack_manifest)
    assert [(e.code, e.path) for e in errors] == [("invalid_prop", "stations/1/prop")]


def test_float_tour_seconds_is_rejected(stack_scene, schema, stack_manifest):
    """JSON Schema treats 30.0 as 30; Kotlin cannot decode it as an Int."""
    broken = _mut(stack_scene, lambda s: s["tour"].update(seconds=30.0))
    errors = validate(broken, schema, stack_manifest)
    assert [(e.code, e.path) for e in errors] == [("invalid_type", "tour/seconds")]
