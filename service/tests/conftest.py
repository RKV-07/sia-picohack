import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")
FIXTURES_BY_TEMPLATE = {
    "stack_tower": "stack_tower.recursion_fact4.json",
    "halving_hall": "halving_hall.binary_search_23.json",
    "room_network": "room_network.bfs_rooms.json",
}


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


@pytest.fixture(scope="session")
def manifests():
    return {
        tid: json.loads((ROOT / "schema" / "templates" / f"{tid}.manifest.json").read_text(encoding="utf-8"))
        for tid in TEMPLATE_IDS
    }


@pytest.fixture(scope="session")
def fixtures():
    return {
        tid: json.loads((ROOT / "fixtures" / name).read_text(encoding="utf-8"))
        for tid, name in FIXTURES_BY_TEMPLATE.items()
    }
