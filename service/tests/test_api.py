"""API tests with a fake LLM injected: no network, no API keys."""
import copy
import json

import pytest
from fastapi.testclient import TestClient

import sia_service.main as main
from sia_service.main import app
from sia_service.providers.llm import FakeLLM, LLMError

client = TestClient(app)


@pytest.fixture(autouse=True)
def _reset_provider(monkeypatch, tmp_path):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("TTS_API_KEY", raising=False)
    monkeypatch.delenv("TRIPO_API_KEY", raising=False)
    monkeypatch.delenv("PLANNER_API_KEY", raising=False)
    yield
    main.set_llm_provider(None)
    main._llm_configured = False
    main.set_asset_providers(None, None)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_post_scenes_envelope_with_no_llm(fixtures):
    main.set_llm_provider(None)
    r = client.post("/scenes", json={"prompt": "explain recursion"})
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"scene", "assets", "source", "trace_id"}
    assert body["source"] == "fallback"
    assert body["assets"] == {}
    assert body["scene"] == fixtures["stack_tower"]


def test_post_scenes_generated_with_fake_llm(fixtures):
    main.set_llm_provider(
        FakeLLM([{"template": "stack_tower"}, copy.deepcopy(fixtures["stack_tower"])])
    )
    r = client.post("/scenes", json={"prompt": "How does recursion work?"})
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "generated"
    assert body["scene"]["template"] == "stack_tower"
    assert body["scene"]["concept"]
    assert body["assets"] == {}
    assert body["trace_id"]


def test_post_scenes_repaired_with_fake_llm(fixtures):
    bad = copy.deepcopy(fixtures["stack_tower"])
    bad["stations"][0]["label"] = "x" * 41
    main.set_llm_provider(
        FakeLLM([{"template": "stack_tower"}, bad, copy.deepcopy(fixtures["stack_tower"])])
    )
    r = client.post("/scenes", json={"prompt": "How does recursion work?"})
    assert r.status_code == 200
    assert r.json()["source"] == "repaired"


def test_post_scenes_falls_back_on_llm_error(fixtures):
    main.set_llm_provider(FakeLLM([{"template": "stack_tower"}, LLMError("down")]))
    r = client.post("/scenes", json={"prompt": "How does recursion work?"})
    assert r.status_code == 200
    assert r.json()["source"] == "fallback"
    assert r.json()["scene"]["template"] == "stack_tower"


def test_post_scenes_body_is_optional():
    main.set_llm_provider(None)
    r = client.post("/scenes")
    assert r.status_code == 200
    assert r.json()["source"] == "fallback"


def test_post_scenes_returns_asset_links_with_fake_providers():
    class _TTS:
        def synthesize(self, lines):
            return {f"audio:{i}": f"https://cdn.test/{i}.mp3" for i in range(len(lines))}

    main.set_llm_provider(None)
    main.set_asset_providers(tts=_TTS())
    body = client.post("/scenes", json={"prompt": "explain recursion"}).json()
    assert body["source"] == "fallback"
    assert len([k for k in body["assets"] if k.startswith("audio:")]) == len(body["scene"]["stations"])


def test_trace_ids_are_unique():
    main.set_llm_provider(None)
    ids = {client.post("/scenes").json()["trace_id"] for _ in range(3)}
    assert len(ids) == 3


def test_missing_fixture_gives_500(monkeypatch, tmp_path):
    main.set_llm_provider(None)
    monkeypatch.setenv("SIA_REPO_ROOT", str(tmp_path))
    r = client.post("/scenes")
    assert r.status_code == 500
    assert r.json()["error"] == "scene_unavailable"


def test_invalid_fixture_gives_500(monkeypatch, tmp_path, scene):
    main.set_llm_provider(None)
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
