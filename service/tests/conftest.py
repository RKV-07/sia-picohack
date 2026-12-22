import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def schema():
    return json.loads((ROOT / "schema" / "scene.schema.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def manifest():
    return json.loads(
        (ROOT / "schema" / "templates" / "stack_tower.manifest.json").read_text(encoding="utf-8")
    )


@pytest.fixture()
def scene():
    path = ROOT / "fixtures" / "stack_tower.recursion_fact4.json"
    return json.loads(path.read_text(encoding="utf-8"))
