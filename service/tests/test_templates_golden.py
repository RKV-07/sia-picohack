"""Golden tests for schema files, all 8 template manifests, and curated exemplars."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sia_service.models import SceneDocument
from sia_service.templates import TemplateRegistry
from sia_service.validator import SceneValidator, validate_manifest_dict

EXPECTED_TEMPLATES = {
    "stack_tower",
    "halving_hall",
    "split_merge_plaza",
    "room_network",
    "locker_wall",
    "stepping_stones",
    "branching_garden",
    "growth_valley",
}


def test_all_eight_templates_present(registry: TemplateRegistry) -> None:
    loaded = {m.id for m in registry.list_manifests()}
    assert loaded == EXPECTED_TEMPLATES


def test_schema_enums_match_template_directories(repo_root: Path, registry: TemplateRegistry) -> None:
    loaded = {m.id for m in registry.list_manifests()}
    dsl_schema = json.loads((repo_root / "schema" / "scene-dsl-v0.schema.json").read_text(encoding="utf-8"))
    manifest_schema = json.loads(
        (repo_root / "schema" / "template-manifest.schema.json").read_text(encoding="utf-8")
    )
    envelope_schema = json.loads(
        (repo_root / "schema" / "response-envelope.schema.json").read_text(encoding="utf-8")
    )

    assert dsl_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert manifest_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert envelope_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert set(dsl_schema["properties"]["template"]["enum"]) == loaded
    assert set(manifest_schema["properties"]["id"]["enum"]) == loaded


def test_every_manifest_and_exemplar_is_valid(registry: TemplateRegistry, validator: SceneValidator) -> None:
    for manifest in registry.list_manifests():
        raw_manifest = registry.get_raw_manifest(manifest.id)
        manifest_issues = validate_manifest_dict(raw_manifest, expected_id=manifest.id)
        assert manifest_issues == [], f"{manifest.id} manifest issues: {manifest_issues}"

        exemplars = registry.get_exemplars(manifest.id)
        assert manifest.default_exemplar in exemplars, f"{manifest.id} missing default exemplar"

        for filename, scene_dict in exemplars.items():
            result = validator.validate(scene_dict)
            assert result.ok, f"{manifest.id}/{filename} failed: {result.errors}"
            assert result.warnings == (), f"{manifest.id}/{filename} warnings: {result.warnings}"
            assert scene_dict["template"] == manifest.id
            roundtrip = SceneDocument.from_dict(scene_dict).to_dict()
            assert roundtrip == scene_dict


def test_optional_jsonschema_draft_2020_12_validation(
    registry: TemplateRegistry,
    validator: SceneValidator,
) -> None:
    pytest.importorskip(
        "jsonschema",
        reason="Optional 'jsonschema' extra not installed (install with pip install -e 'service/[schema]').",
    )
    for manifest in registry.list_manifests():
        validator.validate_with_jsonschema(
            registry.get_raw_manifest(manifest.id),
            schema_name="template-manifest.schema.json",
        )
        for scene_dict in registry.get_exemplars(manifest.id).values():
            validator.validate_with_jsonschema(scene_dict, schema_name="scene-dsl-v0.schema.json")
