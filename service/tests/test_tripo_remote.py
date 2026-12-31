"""The real Tripo client against a fake local server (issue #31). No key or network needed."""
import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from sia_service.providers.tripo import TripoRemote

GLB = b"glTF-bytes"


class FakeTripo:
    """Answers status checks and downloads from scripted lists; the last answer repeats."""

    def __init__(self):
        self.submits = self.polls = self.downloads = 0
        self.submit_code = 200
        self.poll_script = []
        self.download_script = [200]
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, code, body=b""):
                if code == "drop":
                    self.close_connection = True
                    return
                self.send_response(code)
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                self.rfile.read(int(self.headers["content-length"]))
                fake.submits += 1
                self.reply(fake.submit_code, json.dumps({"data": {"task_id": "t1"}}).encode())

            def do_GET(self):
                if self.path == "/model.glb":
                    code = fake.download_script[min(fake.downloads, len(fake.download_script) - 1)]
                    fake.downloads += 1
                    self.reply(code, GLB)
                    return
                step = fake.poll_script[min(fake.polls, len(fake.poll_script) - 1)]
                fake.polls += 1
                if isinstance(step, dict):
                    self.reply(200, json.dumps({"data": step}).encode())
                else:
                    self.reply(step)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        self.thread.start()

    def done(self, field="pbr_model"):
        return {"status": "success", "output": {field: f"{self.url}/model.glb"}}

    def client(self, timeout=5.0):
        return TripoRemote("key", self.url, timeout=timeout, poll_interval=0.01)

    def close(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()


@pytest.fixture
def tripo():
    fake = FakeTripo()
    yield fake
    fake.close()


@pytest.mark.parametrize("field", ["pbr_model", "model", "base_model"])
def test_every_model_field_is_accepted(tripo, field):
    tripo.poll_script = [{"status": "running"}, tripo.done(field)]
    assert tripo.client().generate("tripo:brass_elevator") == GLB


def test_the_best_model_is_preferred(tripo):
    done = tripo.done("pbr_model")
    done["output"].update(model=f"{tripo.url}/wrong", base_model=f"{tripo.url}/wrong")
    tripo.poll_script = [done]
    assert tripo.client().generate("tripo:x") == GLB


def test_finished_without_a_model_is_an_error(tripo):
    tripo.poll_script = [{"status": "success", "output": {}}]
    with pytest.raises(RuntimeError, match="without a model URL"):
        tripo.client().generate("tripo:x")


@pytest.mark.parametrize("error", [408, 425, 429, 500, 502, 503, "drop"])
def test_temporary_errors_do_not_lose_the_model(tripo, error):
    tripo.poll_script = [error, {"status": "running"}, error, tripo.done()]
    tripo.download_script = [error, 200]
    assert tripo.client().generate("tripo:x") == GLB
    assert (tripo.submits, tripo.polls, tripo.downloads) == (1, 4, 2)


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_permanent_errors_stop_at_once(tripo, code):
    tripo.poll_script = [code]
    with pytest.raises(urllib.error.HTTPError):
        tripo.client().generate("tripo:x")
    assert tripo.polls == 1


def test_endless_temporary_errors_stop_at_the_time_limit(tripo):
    tripo.poll_script = [502]
    with pytest.raises(urllib.error.HTTPError):
        tripo.client(timeout=0.2).generate("tripo:x")
    assert tripo.polls > 1


def test_a_failed_submit_is_not_repeated(tripo):
    tripo.submit_code = 502
    with pytest.raises(urllib.error.HTTPError):
        tripo.client().generate("tripo:x")
    assert (tripo.submits, tripo.polls) == (1, 0)


def test_a_failed_task_stops(tripo):
    tripo.poll_script = [{"status": "failed"}]
    with pytest.raises(RuntimeError, match="failed"):
        tripo.client().generate("tripo:x")
    assert tripo.polls == 1
