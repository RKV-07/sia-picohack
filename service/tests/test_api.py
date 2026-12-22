import json

import pytest
from fastapi.testclient import TestClient

from sia_service.main import app
from sia_service.scenes import build_envelope

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.parametrize("kwargs", [{}, {"json": {"prompt": "explain recursion"}}])
def test_post_scenes_envelope(kwargs, scene):
    r = client.post("/scenes", **kwargs)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"scene", "assets", "source", "trace_id"}
    assert body["source"] == "fallback"
    assert body["assets"] == {}
    assert isinstance(body["trace_id"], str) and body["trace_id"]
    assert body["scene"] == scene  # same file as the Kotlin app bundles


def test_post_scenes_returns_four_stations_in_order():
    stations = client.post("/scenes").json()["scene"]["stations"]
    assert [s["anchor"] for s in stations] == ["floor_1", "floor_2", "floor_3", "roof"]


def test_trace_ids_are_unique():
    ids = {client.post("/scenes").json()["trace_id"] for _ in range(3)}
    assert len(ids) == 3


def test_envelope_does_not_alias_scene(scene):
    env = build_envelope(scene)
    env["scene"]["concept"] = "changed"
    assert scene["concept"] != "changed"


def test_missing_fixture_gives_500(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_REPO_ROOT", str(tmp_path))
    r = client.post("/scenes")
    assert r.status_code == 500
    assert r.json()["error"] == "scene_unavailable"


def test_invalid_fixture_gives_500(monkeypatch, tmp_path, scene):
    (tmp_path / "schema" / "templates").mkdir(parents=True)
    (tmp_path / "fixtures").mkdir()
    root = __import__("pathlib").Path(__file__).resolve().parents[2]
    (tmp_path / "schema" / "scene.schema.json").write_text(
        (root / "schema" / "scene.schema.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "schema" / "templates" / "stack_tower.manifest.json").write_text(
        (root / "schema" / "templates" / "stack_tower.manifest.json").read_text(encoding="utf-8"),
        encoding="utf-8")
    scene["stations"] = []
    (tmp_path / "fixtures" / "stack_tower.recursion_fact4.json").write_text(json.dumps(scene))
    monkeypatch.setenv("SIA_REPO_ROOT", str(tmp_path))
    assert client.post("/scenes").status_code == 500
