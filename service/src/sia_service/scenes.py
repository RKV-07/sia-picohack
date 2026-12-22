"""Scene provider. Issue #1: always the curated fixture (source = "fallback")."""
from __future__ import annotations

import copy
import uuid
from typing import Any

from . import paths
from .validation import load_json, load_manifest, load_schema, validate_scene


class FixtureError(RuntimeError):
    """The shared fixture is missing, unreadable, or invalid."""


def load_fallback_scene(name: str = paths.DEFAULT_FIXTURE) -> dict[str, Any]:
    try:
        scene = load_json(paths.fixture_path(name))
        schema = load_schema()
        manifest = load_manifest(scene["template"])
    except (OSError, ValueError, KeyError) as exc:
        raise FixtureError(f"cannot load fixture {name!r}: {exc}") from exc
    errors = validate_scene(scene, schema, manifest)
    if errors:
        raise FixtureError(f"fixture {name!r} is invalid: {'; '.join(errors)}")
    return scene


def build_envelope(scene: dict[str, Any], source: str = "fallback") -> dict[str, Any]:
    """Response envelope from docs/architecture/scene-dsl.md."""
    return {
        "scene": copy.deepcopy(scene),
        "assets": {},
        "source": source,
        "trace_id": uuid.uuid4().hex,
    }


def fallback_envelope() -> dict[str, Any]:
    return build_envelope(load_fallback_scene(), source="fallback")
