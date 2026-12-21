"""Shared fixtures and import path setup so tests run offline from repo root or service/."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SERVICE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVICE_ROOT.parent

if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from sia_service.templates import TemplateRegistry  # noqa: E402
from sia_service.validator import SceneValidator  # noqa: E402


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def registry(repo_root: Path) -> TemplateRegistry:
    return TemplateRegistry(repo_root / "templates")


@pytest.fixture(scope="session")
def validator(registry: TemplateRegistry, repo_root: Path) -> SceneValidator:
    return SceneValidator(registry=registry, schema_dir=repo_root / "schema")
