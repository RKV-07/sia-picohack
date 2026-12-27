"""Locate the shared contract files (schema/, fixtures/) independent of the CWD."""
from __future__ import annotations

import os
from pathlib import Path

# service/src/sia_service/paths.py -> parents[3] is the repository root.
_DEFAULT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_FIXTURE = "stack_tower.recursion_fact4.json"

# Gold fixture per template, used by the fallback when no generated scene survives validation.
FIXTURES_BY_TEMPLATE = {
    "stack_tower": "stack_tower.recursion_fact4.json",
    "halving_hall": "halving_hall.binary_search_23.json",
    "room_network": "room_network.bfs_rooms.json",
}


def repo_root() -> Path:
    override = os.environ.get("SIA_REPO_ROOT")
    return Path(override).expanduser().resolve() if override else _DEFAULT_ROOT


def schema_path() -> Path:
    return repo_root() / "schema" / "scene.schema.json"


def templates_dir() -> Path:
    return repo_root() / "schema" / "templates"


def manifest_path(template_id: str) -> Path:
    return templates_dir() / f"{template_id}.manifest.json"


def fixtures_dir() -> Path:
    return repo_root() / "fixtures"


def fixture_path(name: str = DEFAULT_FIXTURE) -> Path:
    return fixtures_dir() / name


def template_fixture_path(template_id: str) -> Path:
    """Gold fixture for a template; falls back to DEFAULT_FIXTURE for unknown ids."""
    return fixture_path(FIXTURES_BY_TEMPLATE.get(template_id, DEFAULT_FIXTURE))
