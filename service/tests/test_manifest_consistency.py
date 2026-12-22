"""Manifest self-consistency and byte-level properties the Kotlin app also relies on."""
import json
from pathlib import Path

from sia_service.validation import validate_scene

ROOT = Path(__file__).resolve().parents[2]


def test_manifest_is_internally_consistent(manifest, schema):
    anchors = manifest["anchors"]
    defs = manifest["anchor_definitions"]
    assert len(anchors) == len(set(anchors))
    assert set(defs) == set(anchors), "anchor_definitions must cover exactly the anchors"
    assert set(manifest["required_anchors"]) <= set(anchors)
    assert set(manifest["tour_paths"]) == set(manifest["tour_path_definitions"])
    assert 1 <= manifest["max_stations"] <= len(anchors)
    assert manifest["max_stations"] <= schema["properties"]["stations"]["maxItems"]
    assert sorted(d["order"] for d in defs.values()) == list(range(1, len(anchors) + 1))
    for name, d in defs.items():
        assert len(d["position"]) == 3 and len(d["size"]) == 3, name
        assert all(s > 0 for s in d["size"]), name
        assert d["kind"] in {"floor", "roof"}, name


def test_anchors_match_schema_anchor_pattern(manifest, schema):
    import re

    pattern = schema["$defs"]["station"]["properties"]["anchor"]["pattern"]
    assert all(re.search(pattern, a) for a in manifest["anchors"])


def test_tour_path_matches_schema_pattern(manifest, schema):
    import re

    pattern = schema["$defs"]["tour"]["properties"]["path"]["pattern"]
    assert all(re.search(pattern, p) for p in manifest["tour_paths"])


def test_shared_files_are_plain_utf8_without_bom():
    """The Kotlin parser strips a BOM defensively, but the shared files must not contain one."""
    for rel in ["schema/scene.schema.json", "schema/templates/stack_tower.manifest.json",
                "fixtures/stack_tower.recursion_fact4.json"]:
        raw = (ROOT / rel).read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), rel
        raw.decode("utf-8")
        json.loads(raw)


def test_fixture_stations_follow_tower_order(scene, manifest):
    """Stations must ascend the tower: the app highlights them in route order."""
    order = [manifest["anchor_definitions"][s["anchor"]]["order"] for s in scene["stations"]]
    assert order == sorted(order)


def test_fixture_text_limits_by_code_point_and_unicode_words(scene, schema, manifest):
    """Python `len` counts code points like JSON Schema; the Kotlin loader must agree."""
    for s in scene["stations"]:
        assert len(s["label"]) <= 40
        assert len(s["say"].split()) <= 25  # str.split() splits on Unicode whitespace
    assert validate_scene(scene, schema, manifest) == []
