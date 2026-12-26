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


def build_envelope(
    scene: dict[str, Any], source: str = "fallback", assets: dict[str, str] | None = None
) -> dict[str, Any]:
    """Response envelope from docs/architecture/scene-dsl.md."""
    return {
        "scene": copy.deepcopy(scene),
        "assets": dict(assets or {}),
        "source": source,
        "trace_id": uuid.uuid4().hex,
    }


def fallback_envelope(template_id: str | None = None, prompt: str | None = None) -> dict[str, Any]:
    """Fallback envelope; with no arguments it is the default curated scene (Issue #1 behaviour)."""
    if template_id is None and prompt is None:
        return build_envelope(load_fallback_scene(), source="fallback")
    from .fallback import pick_fallback

    return build_envelope(pick_fallback(template_id, prompt), source="fallback")


def template_fallback_scene(template_id: str | None) -> dict[str, Any]:
    """Gold fixture for a template; unknown or missing ids fall back to DEFAULT_FIXTURE."""
    if template_id:
        try:
            return load_fallback_scene(paths.template_fixture_path(template_id).name)
        except FixtureError:
            pass
    return load_fallback_scene()
