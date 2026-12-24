"""HttpLLMProvider against a local server: every failure must be an LLMError, never a crash."""
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from sia_service import main
from sia_service.orchestrator import generate_scene
from sia_service.providers.llm import HttpLLMProvider, LLMError

SECRET = "sk-dummy-secret"


def _reply(body: bytes, status: int = 200, length: int | None = None):
    def send(handler):
        handler.send_response(status)
        handler.send_header("content-length", str(len(body) if length is None else length))
        handler.end_headers()
        handler.wfile.write(body)

    return send


def _chat(content) -> bytes:
    return json.dumps({"choices": [{"message": {"content": content}}]}).encode()


@pytest.fixture()
def serve():
    """Start a server that answers every POST with ``send``; returns (base_url, requests)."""
    servers = []

    def start(send):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["content-length"]))
                requests.append((self.path, self.headers["authorization"], json.loads(body)))
                send(self)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}", requests

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


BAD_REPLIES = {
    "http_error": _reply(b'{"error": "quota"}', status=429),
    "connection_dropped": _reply(b'{"cho', length=500),
    "not_http": lambda handler: handler.wfile.write(b"garbage\r\n\r\n"),
    "not_json": _reply(b"<html>"),
    "not_utf8": _reply(b"\xff\xfe"),
    "no_choices": _reply(b'{"choices": []}'),
    "null_content": _reply(_chat(None)),
    "content_not_json": _reply(_chat("Sorry, I cannot help.")),
    "content_not_an_object": _reply(_chat("[1]")),
}
BAD_URLS = ["api.example.com/v1", "http://[bad", "http://exa mple/v1"]


def test_success_sends_the_documented_request(serve):
    url, requests = serve(_reply(_chat('{"ok": true}')))
    schema = {"type": "object"}
    llm = HttpLLMProvider(SECRET, url + "/", "test-model")
    assert llm.generate_json("sys", "user", schema, timeout=5) == {"ok": True}
    path, authorization, payload = requests[0]
    assert path == "/chat/completions"
    assert authorization == f"Bearer {SECRET}"
    assert payload["model"] == "test-model"
    assert [m["content"] for m in payload["messages"]] == ["sys", "user"]
    assert payload["response_format"]["json_schema"]["schema"] == schema


@pytest.mark.parametrize("name", BAD_REPLIES)
def test_bad_reply_raises_llm_error(name, serve):
    url, _ = serve(BAD_REPLIES[name])
    with pytest.raises(LLMError):
        HttpLLMProvider(SECRET, url).generate_json("s", "u", {}, timeout=5)


@pytest.mark.parametrize("url", BAD_URLS)
def test_malformed_base_url_raises_llm_error(url):
    with pytest.raises(LLMError):
        HttpLLMProvider(SECRET, url).generate_json("s", "u", {}, timeout=5)


def test_unreachable_server_raises_llm_error():
    with pytest.raises(LLMError):
        HttpLLMProvider(SECRET, "http://127.0.0.1:9").generate_json("s", "u", {}, timeout=5)


@pytest.mark.parametrize("name", ["connection_dropped", "not_http"])
def test_scenes_endpoint_survives_a_broken_provider(name, serve):
    url, _ = serve(BAD_REPLIES[name])
    main.set_llm_provider(HttpLLMProvider(SECRET, url))
    try:
        response = TestClient(main.app).post("/scenes", json={"prompt": "how does recursion work"})
    finally:
        main.set_llm_provider(None)
    assert response.status_code == 200
    assert response.json()["source"] == "fallback"


@pytest.mark.parametrize("from_env", [True, False])
def test_whitespace_around_the_key_is_ignored(from_env, serve, monkeypatch):
    url, requests = serve(_reply(_chat("{}")))
    monkeypatch.setenv("PLANNER_API_KEY", f" {SECRET}\n")
    monkeypatch.setenv("PLANNER_BASE_URL", url)
    llm = HttpLLMProvider.from_env() if from_env else HttpLLMProvider(f"{SECRET}\n", url)
    llm.generate_json("s", "u", {}, timeout=5)
    assert requests[0][1] == f"Bearer {SECRET}"


def test_blank_key_means_offline(monkeypatch):
    monkeypatch.setenv("PLANNER_API_KEY", " \n")
    assert HttpLLMProvider.from_env() is None


@pytest.mark.parametrize("key", [f"{SECRET}\nX", f"{SECRET}\u2026"])
def test_unusable_key_never_reaches_the_trace_or_log(key, caplog):
    caplog.set_level(logging.DEBUG)
    envelope, trace = generate_scene("recursion", HttpLLMProvider(key, "http://127.0.0.1:9"))
    assert envelope["source"] == "fallback"
    assert trace.errors
    assert SECRET not in f"{trace.to_dict()}{envelope}{caplog.text}"
