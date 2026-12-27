"""Odd LLM replies, damaged files and slow providers must never break a scene (issue #26)."""
import copy
import importlib.util
import json
import os
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sia_service import main, paths
from sia_service.cache import DiskCache, tripo_filename
from sia_service.orchestrator import generate_scene
from sia_service.providers import llm as llm_mod
from sia_service.providers.llm import FakeLLM, HttpLLMProvider, LLMError, provider_schema
from sia_service.providers.tripo import CachedTripoProvider, TripoRemote
from sia_service.providers.tts import CachedTTSProvider, TTSRemote
from sia_service.router import ROUTER_SCHEMA
from sia_service.validation import load_schema
from sia_service.validator import validate

SHOWCASE_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_showcase.py"
SECRET = "sk-dummy-secret"


@pytest.fixture()
def serve():
    """Start a local server; ``handle(handler, body)`` answers each request."""
    servers = []

    def start(handle):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def _any(self):
                body = self.rfile.read(int(self.headers.get("content-length") or 0))
                requests.append((self.command, self.path, self.headers.get("authorization"), body))
                handle(self, body)

            do_GET = do_POST = _any

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}", requests

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def _send(handler, body, status=200):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    handler.send_response(status)
    handler.send_header("content-length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


@pytest.fixture()
def post():
    def send(prompt, llm=None):
        main.set_llm_provider(llm)
        return TestClient(main.app, raise_server_exceptions=False).post("/scenes", json={"prompt": prompt})

    yield send
    main.set_llm_provider(None)
    main._llm_configured = False


@pytest.fixture()
def repo_copy(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    for folder in ("schema", "fixtures"):
        shutil.copytree(paths.repo_root() / folder, root / folder)
    monkeypatch.setenv("SIA_REPO_ROOT", str(root))
    return root


# --- planner request -------------------------------------------------------


@pytest.mark.parametrize("schema", [load_schema(), ROUTER_SCHEMA], ids=["scene", "router"])
def test_every_node_in_the_strict_schema_has_a_type(schema):
    missing = []

    def walk(node, where):
        if "type" not in node and "anyOf" not in node:
            missing.append(where)
        for name, child in node.get("properties", {}).items():
            walk(child, f"{where}/{name}")
        if "items" in node:
            walk(node["items"], f"{where}/items")

    walk(provider_schema(schema), "")
    assert missing == []


def test_strict_schema_types_match_the_enum_values():
    props = provider_schema(load_schema())["properties"]
    assert props["dsl_version"]["type"] == "string"
    assert props["template"]["type"] == "string"
    assert props["tour"]["properties"]["seconds"]["type"] == "integer"


def test_slow_reply_stops_at_the_time_budget(serve):
    def trickle(handler, body):
        handler.send_response(200)
        handler.end_headers()
        try:
            for _ in range(30):
                handler.wfile.write(b"\n")
                handler.wfile.flush()
                time.sleep(0.1)
        except OSError:
            pass  # the client gave up, as it should

    url, _ = serve(trickle)
    started = time.monotonic()
    with pytest.raises(LLMError):
        HttpLLMProvider(SECRET, url).generate_json("s", "u", {}, timeout=0.4)
    assert time.monotonic() - started < 1.5


def test_very_deep_reply_is_an_llm_error(serve):
    deep = '{"a":' * 5000 + "1" + "}" * 5000
    url, _ = serve(lambda h, body: _send(h, {"choices": [{"message": {"content": deep}}]}))
    with pytest.raises(LLMError):
        HttpLLMProvider(SECRET, url).generate_json("s", "u", {}, timeout=5)


# --- odd scenes ------------------------------------------------------------


@pytest.mark.parametrize("field", ["concept", "label", "say"])
def test_half_an_emoji_never_reaches_the_response(field, fixtures, post):
    bad = copy.deepcopy(fixtures["stack_tower"])
    target = bad if field == "concept" else bad["stations"][0]
    target[field] = "Floor \ud83d"
    response = post("recursion", FakeLLM([{"template": "stack_tower"}, bad, fixtures["stack_tower"]]))
    assert response.status_code == 200
    assert response.json()["source"] == "repaired"


@pytest.mark.parametrize("text", ["This costs O(2ⁿ) calls.", "The set ℕ has no end."])
def test_maths_letters_are_english(text, fixtures, schema, manifests):
    scene = copy.deepcopy(fixtures["stack_tower"])
    scene["stations"][0]["say"] = text
    assert validate(scene, schema, manifests["stack_tower"]) == []


def test_repair_call_gets_the_original_scene_and_its_errors(fixtures):
    bad = copy.deepcopy(fixtures["stack_tower"])
    bad["stations"][0]["say"] = " ".join(["wordy"] * 26)
    llm = FakeLLM([{"template": "stack_tower"}, bad, fixtures["stack_tower"]])
    generate_scene("how does recursion work", llm)
    request = llm.calls[2]["user"]
    assert "[say_too_many_words] stations/0/say" in request
    assert bad["stations"][0]["say"] in request


# --- backup scene ----------------------------------------------------------


@pytest.mark.parametrize(
    "prompt", ["How does Dijkstra find the shortest path?", "graph search", "What is a cycle in a graph?"]
)
def test_out_of_domain_reply_still_gets_the_nearest_topic(prompt):
    envelope, trace = generate_scene(prompt, FakeLLM([{"template": "out_of_domain"}]))
    assert envelope["source"] == "fallback"
    assert envelope["scene"]["template"] == "room_network"
    assert trace.template == "out_of_domain"


@pytest.mark.parametrize("damage", ["{", "[]"])
@pytest.mark.parametrize("damaged", ["halving_hall", "stack_tower"])
def test_one_damaged_manifest_does_not_break_requests(damaged, damage, repo_copy, fixtures, post):
    (repo_copy / "schema" / "templates" / f"{damaged}.manifest.json").write_text(damage, encoding="utf-8")
    response = post("recursion", FakeLLM([{"template": "stack_tower"}, fixtures["stack_tower"]]))
    assert response.status_code == 200
    assert response.json()["source"] == ("fallback" if damaged == "stack_tower" else "generated")


@pytest.mark.parametrize("damage", ["{", "[]"])
@pytest.mark.parametrize("prompt", ["", "explain recursion", "weather tomorrow"])
def test_damaged_default_fixture_uses_another_backup_scene(prompt, damage, repo_copy, post):
    (repo_copy / "fixtures" / paths.DEFAULT_FIXTURE).write_text(damage, encoding="utf-8")
    response = post(prompt)
    assert response.status_code == 200
    assert response.json()["scene"]["template"] in ("halving_hall", "room_network")


def test_damaged_schema_reports_scene_unavailable(repo_copy, post):
    (repo_copy / "schema" / "scene.schema.json").write_text("{", encoding="utf-8")
    response = post("explain recursion")
    assert response.status_code == 500
    assert response.json()["error"] == "scene_unavailable"


# --- assets ----------------------------------------------------------------


def test_asset_folder_from_dotenv_works_before_the_first_scene(tmp_path, monkeypatch):
    cache = DiskCache(tmp_path / "cache")
    cache.put("tts_x.mp3", b"mp3")
    monkeypatch.setenv("SIA_CACHE_DIR", "")  # registers the variable so monkeypatch restores it
    monkeypatch.delenv("SIA_CACHE_DIR")
    monkeypatch.setattr(llm_mod, "_SERVICE_DIR", tmp_path)
    (tmp_path / ".env").write_text(f"SIA_CACHE_DIR={cache.root}\n", encoding="utf-8")
    try:
        assert TestClient(main.app).get("/assets/tts_x.mp3").content == b"mp3"
    finally:
        os.environ.pop("SIA_CACHE_DIR", None)


def test_asset_with_a_very_long_name_or_no_content_is_404(tmp_path, monkeypatch):
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path))
    (tmp_path / "empty.mp3").write_bytes(b"")
    client = TestClient(main.app, raise_server_exceptions=False)
    assert client.get("/assets/" + "a" * 400).status_code == 404
    assert client.get("/assets/empty.mp3").status_code == 404


def test_tts_client_sends_the_documented_request(serve):
    url, requests = serve(lambda h, body: _send(h, b"mp3"))
    assert TTSRemote(f"{SECRET}\n", url + "/", "m").speak("Hello.", "nova") == b"mp3"
    method, path, authorization, body = requests[0]
    assert (method, path, authorization) == ("POST", "/audio/speech", f"Bearer {SECRET}")
    assert json.loads(body) == {"model": "m", "voice": "nova", "input": "Hello.", "response_format": "mp3"}


def _tripo_server(serve, *states):
    replies = iter(states)

    def handle(handler, body):
        if handler.path == "/model.glb":
            return _send(handler, b"glb")
        if handler.command == "POST":
            return _send(handler, {"data": {"task_id": "t1"}})
        data = {"status": next(replies)}
        if data["status"] == "success":
            data["output"] = {"pbr_model": f"http://{handler.headers['host']}/model.glb"}
        return _send(handler, {"data": data})

    return serve(handle)


def test_tripo_client_submits_polls_and_downloads(serve):
    url, requests = _tripo_server(serve, "running", "success")
    remote = TripoRemote(f"{SECRET}\n", url, poll_interval=0)
    assert remote.generate("tripo:brass_elevator") == b"glb"
    assert [r[:2] for r in requests] == [
        ("POST", "/task"), ("GET", "/task/t1"), ("GET", "/task/t1"), ("GET", "/model.glb")
    ]
    assert requests[0][2] == f"Bearer {SECRET}"
    assert json.loads(requests[0][3]) == {"type": "text_to_model", "prompt": "brass elevator"}


def test_tripo_client_reports_a_failed_task(serve):
    url, _ = _tripo_server(serve, "failed")
    with pytest.raises(RuntimeError, match="failed"):
        TripoRemote(SECRET, url, poll_interval=0).generate("tripo:x")


def test_provider_failure_is_logged_without_the_key(tmp_path, serve, caplog):
    url, _ = serve(lambda h, body: _send(h, {"error": SECRET}, status=401))
    cache = DiskCache(tmp_path)
    assert CachedTTSProvider(cache, TTSRemote(SECRET, url), "nova").synthesize(["Hi."]) == {}
    assert CachedTripoProvider(cache, TripoRemote(SECRET, url)).resolve(["tripo:x"]) == {}
    assert caplog.text.count("HTTP 401") == 2
    assert SECRET not in caplog.text
    assert cache.get(tripo_filename("tripo:x")) is None


@pytest.fixture()
def showcase(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("build_showcase", SHOWCASE_SCRIPT)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setenv("SIA_CACHE_DIR", str(tmp_path / "cache"))
    return script


@pytest.mark.parametrize("status, code", [(200, 0), (401, 1)])
def test_build_showcase_exit_code_shows_missing_clips(status, code, showcase, serve, monkeypatch, capsys):
    url, _ = serve(lambda h, body: _send(h, b"mp3", status=status))
    monkeypatch.setenv("TTS_API_KEY", SECRET)
    monkeypatch.setenv("TTS_BASE_URL", url)
    assert showcase.main() == code
    assert ("stack_tower: 4 of 4 assets" if code == 0 else "stack_tower: 0 of 4 assets") in capsys.readouterr().out


def test_build_showcase_without_keys_is_not_an_error(showcase):
    assert showcase.main() == 0


def test_build_showcase_counts_a_skipped_scene_as_missing(showcase, serve, monkeypatch, repo_copy, scene):
    scene["stations"][0]["say"] = ""
    (repo_copy / "fixtures" / paths.DEFAULT_FIXTURE).write_text(json.dumps(scene), encoding="utf-8")
    url, _ = serve(lambda h, body: _send(h, b"mp3"))
    monkeypatch.setenv("TTS_API_KEY", SECRET)
    monkeypatch.setenv("TTS_BASE_URL", url)
    assert showcase.main() == 1


def test_build_showcase_says_when_the_voice_key_is_missing(showcase, monkeypatch, capsys):
    monkeypatch.setenv("TRIPO_API_KEY", SECRET)
    assert showcase.main() == 1
    assert "TTS_API_KEY is not set" in capsys.readouterr().out


def test_empty_provider_reply_is_logged(tmp_path, serve, caplog):
    url, _ = serve(lambda h, body: _send(h, b""))
    assert CachedTTSProvider(DiskCache(tmp_path), TTSRemote(SECRET, url), "nova").synthesize(["Hi."]) == {}
    assert "empty reply" in caplog.text
