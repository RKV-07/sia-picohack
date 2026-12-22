"""Locate the shared contract files (schema/, fixtures/) independent of the CWD."""
from __future__ import annotations

import os
from pathlib import Path

# service/src/sia_service/paths.py -> parents[3] is the repository root.
_DEFAULT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_FIXTURE = "stack_tower.recursion_fact4.json"


def repo_root() -> Path:
    override = os.environ.get("SIA_REPO_ROOT")
    return Path(override).expanduser().resolve() if override else _DEFAULT_ROOT


def schema_path() -> Path:
    return repo_root() / "schema" / "scene.schema.json"


def manifest_path(template_id: str) -> Path:
    return repo_root() / "schema" / "templates" / f"{template_id}.manifest.json"


def fixture_path(name: str = DEFAULT_FIXTURE) -> Path:
    return repo_root() / "fixtures" / name
