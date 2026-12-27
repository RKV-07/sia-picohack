"""String-returning facade over validator.py (kept for existing callers and tests)."""
from __future__ import annotations

from typing import Any

from .validator import (
    ValidationError,
    available_templates,
    content_errors,
    load_json,
    load_manifest,
    load_schema,
    schema_errors as _schema_errors,
    template_errors as _template_errors,
    validate,
)


def schema_errors(scene: Any, schema: dict) -> list[str]:
    return [str(e) for e in _schema_errors(scene, schema)]


def template_errors(scene: dict, manifest: dict) -> list[str]:
    return [str(e) for e in _template_errors(scene, manifest)]


def validate_scene(scene: Any, schema: dict, manifest: dict | None = None) -> list[str]:
    """Return a list of error strings; empty means valid."""
    return [str(e) for e in validate(scene, schema, manifest)]
