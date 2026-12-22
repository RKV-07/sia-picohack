"""Scene validation: JSON Schema + template-manifest rules (see validator.md)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import paths


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def schema_errors(scene: Any, schema: dict) -> list[str]:
    validator = Draft202012Validator(schema)
    return [
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in sorted(validator.iter_errors(scene), key=lambda e: list(e.absolute_path))
    ]


def template_errors(scene: dict, manifest: dict) -> list[str]:
    """Rules that JSON Schema cannot express; assumes the scene passed the schema."""
    errors: list[str] = []
    stations = scene["stations"]
    anchors = [s["anchor"] for s in stations]

    if scene["template"] != manifest["id"]:
        errors.append(f"template {scene['template']!r} does not match manifest {manifest['id']!r}")
    if len(stations) > manifest["max_stations"]:
        errors.append(f"{len(stations)} stations exceeds max_stations={manifest['max_stations']}")
    for anchor in anchors:
        if anchor not in manifest["anchors"]:
            errors.append(f"unknown anchor {anchor!r}")
    for anchor in sorted({a for a in anchors if anchors.count(a) > 1}):
        errors.append(f"duplicate anchor {anchor!r}")
    for anchor in manifest["required_anchors"]:
        if anchor not in anchors:
            errors.append(f"missing required anchor {anchor!r}")
    if scene["tour"]["path"] not in manifest["tour_paths"]:
        errors.append(f"tour.path {scene['tour']['path']!r} not in {manifest['tour_paths']}")
    return errors


def validate_scene(scene: Any, schema: dict, manifest: dict | None = None) -> list[str]:
    """Return a list of error strings; empty means valid."""
    errors = schema_errors(scene, schema)
    if errors or manifest is None:
        return errors
    return template_errors(scene, manifest)


def load_schema() -> dict:
    return load_json(paths.schema_path())


def load_manifest(template_id: str) -> dict:
    return load_json(paths.manifest_path(template_id))
