"""Knowledge base & agent tools: curated collections, filtering, search, manifests."""
import json

import pytest

from sia_service import paths
from sia_service.rag import (
    concepts,
    exemplars,
    get_exemplars,
    get_template_manifest,
    list_props,
    props,
    search_concepts,
)
from sia_service.validation import validate_scene

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")


def test_concepts_cover_every_w2_template():
    items = concepts()
    assert len(items) >= 9
    by_template = {}
    for c in items:
        by_template.setdefault(c["template"], []).append(c)
    assert set(by_template) == set(TEMPLATE_IDS)
    for tid in TEMPLATE_IDS:
        assert len(by_template[tid]) >= 3
    for c in items:
        assert c["id"] and c["title"] and c["text"]
        assert len(c["text"].split()) <= 80


def test_props_are_curated_and_cover_every_template():
    items = props()
    assert items
    for p in items:
        assert p["slug"].startswith("lib:")
        assert p["templates"]
        assert p["description"]
        assert set(p["templates"]) <= set(TEMPLATE_IDS)
    for tid in TEMPLATE_IDS:
        assert list_props(tid), tid


def test_exemplars_are_the_valid_gold_fixtures(schema, manifests):
    items = exemplars()
    assert {s["template"] for s in items} == set(TEMPLATE_IDS)
    for scene in items:
        assert validate_scene(scene, schema, manifests[scene["template"]]) == []


def test_exemplars_filter_by_template():
    assert [s["template"] for s in exemplars("halving_hall")] == ["halving_hall"]
    assert exemplars("nope") == []


def test_get_exemplars_respects_k():
    assert len(get_exemplars("stack_tower", k=1)) == 1
    assert len(get_exemplars("stack_tower", k=5)) == 1
    assert get_exemplars("stack_tower", k=0) == []


def test_list_props_filters_by_template():
    assert {p["slug"] for p in list_props("room_network")} == {"lib:floor_lamp", "lib:room_beacon", "lib:signpost"}
    assert all("lib:brass_elevator" != p["slug"] for p in list_props("halving_hall"))


def test_search_concepts_finds_the_right_family():
    hits = search_concepts("how does recursion and the call stack work", template="stack_tower")
    assert hits and hits[0]["id"].startswith("stack_tower.")
    hits = search_concepts("binary search sorted list", template="halving_hall")
    assert hits and hits[0]["id"].startswith("halving_hall.")
    hits = search_concepts("breadth first search graph rooms", template="room_network")
    assert hits and hits[0]["id"].startswith("room_network.")


def test_search_concepts_filters_by_template_and_returns_nothing_for_junk():
    assert all(c["template"] == "stack_tower" for c in search_concepts("recursion", template="stack_tower"))
    assert search_concepts("recursion", template="room_network") == []
    assert search_concepts("zzzz qqqq", template="stack_tower") == []
    assert search_concepts("", template="stack_tower") == []
    assert search_concepts("recursion", k=0) == []


def test_get_template_manifest_returns_the_shared_file():
    for tid in TEMPLATE_IDS:
        manifest = get_template_manifest(tid)
        raw = json.loads(paths.manifest_path(tid).read_text(encoding="utf-8"))
        assert manifest == raw
        assert manifest["id"] == tid


def test_get_template_manifest_unknown_template_raises():
    with pytest.raises(OSError):
        get_template_manifest("nope")
