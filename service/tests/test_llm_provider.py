"""LLM provider tests: strict schema adaptation, .env loading, error diagnostics, null stripping."""
import json
import urllib.error
from io import BytesIO

import pytest

from sia_service.providers import llm as llm_mod
from sia_service.providers.llm import (
    HttpLLMProvider,
    LLMError,
    _load_dotenv,
    provider_schema,
    strip_nulls,
)
from sia_service.validation import load_schema


def test_provider_schema_is_strict_and_self_contained():
    schema = load_schema()
    out = provider_schema(schema)
    dumped = json.dumps(out)
    assert "$ref" not in dumped and "$defs" not in dumped
    assert "pattern" not in dumped and "minLength" not in dumped and "maxLength" not in dumped
    assert "$schema" not in dumped and "$id" not in dumped
    assert out["additionalProperties"] is False
    assert set(out["required"]) == {"dsl_version", "template", "concept", "stations", "tour"}
    assert out["properties"]["dsl_version"] == {"enum": ["0"]}
    station = out["properties"]["stations"]["items"]
    assert set(station["required"]) == {"anchor", "label", "say", "prop"}
    assert station["properties"]["prop"]["type"] == ["string", "null"]
    assert station["properties"]["label"]["type"] == "string"


def test_provider_schema_keeps_structure():
    out = provider_schema(load_schema())
    stations = out["properties"]["stations"]
    assert stations["type"] == "array"
    assert stations["items"]["type"] == "object"
    assert "enum" in out["properties"]["template"]
    tour = out["properties"]["tour"]
    assert tour["required"] == ["seconds", "path"]
    assert tour["properties"]["seconds"] == {"enum": [30]}


def test_strip_nulls_drops_optional_fields_and_keeps_the_rest():
    assert strip_nulls({"a": 1, "b": None, "c": [{"d": None, "e": 2}]}) == {"a": 1, "c": [{"e": 2}]}


def test_load_dotenv_reads_values_without_overriding(monkeypatch, tmp_path):
    import os

    monkeypatch.delenv("PLANNER_TEST_KEY", raising=False)
    monkeypatch.setenv("PLANNER_KEEP_KEY", "from-env")
    p = tmp_path / ".env"
    p.write_text("# comment\nPLANNER_TEST_KEY=abc\nPLANNER_KEEP_KEY=from-file\n", encoding="utf-8")
    _load_dotenv(p)
    try:
        assert os.environ["PLANNER_TEST_KEY"] == "abc"
        assert os.environ["PLANNER_KEEP_KEY"] == "from-env"
    finally:
        os.environ.pop("PLANNER_TEST_KEY", None)


def test_from_env_returns_none_without_key(monkeypatch, tmp_path):
    monkeypatch.delenv("PLANNER_API_KEY", raising=False)
    monkeypatch.setattr(llm_mod, "_SERVICE_DIR", tmp_path)
    monkeypatch.chdir(tmp_path)
    assert HttpLLMProvider.from_env() is None


def _fake_urlopen(captured):
    class _Resp(BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen(request, timeout=None):
        captured["request"] = request
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        body = {"choices": [{"message": {"content": json.dumps({
            "template": "stack_tower",
            "stations": [{"anchor": "roof", "label": "l", "say": "s", "prop": None}],
        })}}]}
        return _Resp(json.dumps(body).encode("utf-8"))

    return urlopen


def test_generate_json_sends_strict_adapted_schema_and_strips_nulls(monkeypatch):
    captured = {}
    monkeypatch.setattr(llm_mod.urllib.request, "urlopen", _fake_urlopen(captured))
    provider = HttpLLMProvider(api_key="k", base_url="https://example.test/v1", model="m")
    result = provider.generate_json("sys", "user", load_schema(), timeout=5)

    payload = captured["payload"]
    assert payload["model"] == "m"
    assert payload["response_format"]["type"] == "json_schema"
    fmt = payload["response_format"]["json_schema"]
    assert fmt["strict"] is True
    assert "$ref" not in json.dumps(fmt["schema"])
    assert captured["timeout"] == 5
    assert captured["request"].headers["Authorization"] == "Bearer k"
    assert result == {"template": "stack_tower", "stations": [{"anchor": "roof", "label": "l", "say": "s"}]}


def test_http_error_includes_status_and_body(monkeypatch):
    def urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 400, "Bad Request", {}, BytesIO(b'{"error":"bad schema"}')
        )

    monkeypatch.setattr(llm_mod.urllib.request, "urlopen", urlopen)
    provider = HttpLLMProvider(api_key="k")
    with pytest.raises(LLMError) as exc:
        provider.generate_json("sys", "user", load_schema())
    assert "400" in str(exc.value) and "bad schema" in str(exc.value)


def test_network_error_is_wrapped(monkeypatch):
    def urlopen(request, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(llm_mod.urllib.request, "urlopen", urlopen)
    with pytest.raises(LLMError, match="LLM request failed"):
        HttpLLMProvider(api_key="k").generate_json("s", "u", load_schema())
