"""LLM providers: one interface, a real HTTP implementation and an offline fake."""
from __future__ import annotations

import copy
import http.client
import json
import logging
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable

log = logging.getLogger("sia_service")

# service/src/sia_service/providers/llm.py -> parents[3] is the service/ directory.
_SERVICE_DIR = Path(__file__).resolve().parents[3]

# Keywords that strict JSON-schema response formats reject. The validator enforces the real
# rules afterwards (length, patterns, enums), so the LLM-facing schema can drop them.
_UNSUPPORTED = frozenset(
    {
        "$schema",
        "$id",
        "$defs",
        "$comment",
        "title",
        "description",
        "default",
        "minLength",
        "maxLength",
        "pattern",
        "format",
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "multipleOf",
        "minItems",
        "maxItems",
        "uniqueItems",
        "minProperties",
        "maxProperties",
    }
)
_COMBINATORS = ("anyOf", "oneOf", "allOf")
_JSON_TYPES = {str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null"}


class LLMError(RuntimeError):
    """The LLM call failed, timed out, or returned something unparseable."""


@runtime_checkable
class LLMProvider(Protocol):
    def generate_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Return a JSON object constrained by ``schema``."""
        ...


class FakeLLM:
    """Scripted provider for tests and offline runs.

    ``responses`` is a list of dicts (returned in order), Exceptions (raised in order), or
    callables ``(system, user, schema) -> dict``. Every call is recorded in ``calls``.
    """

    def __init__(self, responses: list[Any] | None = None):
        self._responses = list(responses or [])
        self.calls: list[dict[str, Any]] = []

    def generate_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout: float | None = None
    ) -> dict[str, Any]:
        self.calls.append({"system": system, "user": user, "schema": schema, "timeout": timeout})
        if not self._responses:
            raise LLMError("FakeLLM has no scripted response left")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        if callable(item):
            item = item(system, user, schema)
        if not isinstance(item, dict):
            raise LLMError(f"FakeLLM response must be a dict, got {type(item).__name__}")
        return item


def _nullable(node: Any) -> Any:
    """Allow ``null`` for a property so strict mode can mark it required."""
    if not isinstance(node, dict):
        return node
    node = dict(node)
    if "type" in node:
        t = node["type"]
        if isinstance(t, str):
            if t != "null":
                node["type"] = [t, "null"]
        elif isinstance(t, list) and "null" not in t:
            node["type"] = [*t, "null"]
        return node
    node["anyOf"] = [*node.get("anyOf", []), {"type": "null"}]
    return node


def _strictify(node: Any) -> Any:
    """Make an object schema valid for strict JSON-schema mode."""
    if not isinstance(node, dict):
        return node
    node = dict(node)
    if "const" in node:
        node["enum"] = [node["const"]]
        node.pop("const")
    if node.get("enum") and "type" not in node:
        types = sorted({_JSON_TYPES[type(value)] for value in node["enum"]})
        node["type"] = types[0] if len(types) == 1 else types
    if isinstance(node.get("properties"), dict):
        props = {k: _strictify(v) for k, v in node["properties"].items()}
        required = set(node.get("required", []))
        for key in props:
            if key not in required:
                props[key] = _nullable(props[key])
        node["properties"] = props
        node["required"] = list(props)
        node["additionalProperties"] = False
    if "items" in node:
        node["items"] = _strictify(node["items"])
    for combo in _COMBINATORS:
        if isinstance(node.get(combo), list):
            node[combo] = [_strictify(x) for x in node[combo]]
    return node


def provider_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Adapt a canonical Draft 2020-12 schema to the strict structured-output subset.

    - inlines ``$ref`` / ``$defs`` so providers never see references
    - drops keywords strict mode rejects (``pattern``, ``minLength``, ``$schema``, ...)
    - converts ``const`` to a one-value ``enum`` and gives every ``enum`` a ``type``
    - makes every object property required and marks optional properties nullable
    """
    defs = schema.get("$defs", {}) if isinstance(schema, dict) else {}

    def resolve(node: Any, seen: frozenset[str]) -> Any:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                name = ref.rsplit("/", 1)[-1]
                if name in defs and name not in seen:
                    base = resolve(defs[name], seen | {name})
                    extra = {k: v for k, v in node.items() if k != "$ref"}
                    return resolve({**base, **extra}, seen)
                return {}
            out: dict[str, Any] = {}
            for key, value in node.items():
                if key in _UNSUPPORTED:
                    continue
                if key == "properties" and isinstance(value, dict):
                    out[key] = {k: resolve(v, seen) for k, v in value.items()}
                elif key == "items":
                    out[key] = resolve(value, seen)
                elif key in _COMBINATORS and isinstance(value, list):
                    out[key] = [resolve(v, seen) for v in value]
                else:
                    out[key] = copy.deepcopy(value)
            return out
        if isinstance(node, list):
            return [resolve(x, seen) for x in node]
        return node

    return _strictify(resolve(schema, frozenset()))


def strip_nulls(value: Any) -> Any:
    """Drop ``None`` values from nested dicts (nullable filler fields from strict mode)."""
    if isinstance(value, dict):
        return {k: strip_nulls(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [strip_nulls(v) for v in value]
    return value


def _load_dotenv(path: Path) -> None:
    """Tiny .env reader: KEY=value lines, never overriding variables already set."""
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        # Only the error type: the message can quote file contents, which may be a key.
        log.warning("ignoring %s: cannot read it as UTF-8 (%s)", path, type(exc).__name__)
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and "\0" not in line and key not in os.environ:
            os.environ[key] = value


def load_env() -> None:
    """Load ``service/.env`` and ``./.env``. Call before reading any provider or cache setting."""
    _load_dotenv(_SERVICE_DIR / ".env")
    _load_dotenv(Path.cwd() / ".env")


def _within(seconds: float, call: Callable[[], Any]) -> Any:
    """Run ``call`` with a limit on its total time; a socket timeout only limits each read."""
    outcome: dict[str, Any] = {}

    def run() -> None:
        try:
            outcome["value"] = call()
        except Exception as exc:  # noqa: BLE001 - raised again in the calling thread
            outcome["error"] = exc

    worker = threading.Thread(target=run, name="sia-llm", daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        raise TimeoutError(f"no complete reply within {seconds:.1f} s")
    if "error" in outcome:
        raise outcome["error"]
    return outcome["value"]


def _open_json(request: urllib.request.Request, timeout: float) -> Any:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:800]
        except Exception:  # noqa: BLE001 - best-effort error detail
            pass
        raise LLMError(f"LLM HTTP {exc.code}: {detail or exc.reason}") from exc


class HttpLLMProvider:
    """OpenAI-compatible chat-completions client with JSON-schema response format.

    Config comes from environment variables (``service/.env`` is loaded if present) so keys never
    live in code or the APK: ``PLANNER_API_KEY`` (required), ``PLANNER_BASE_URL``,
    ``PLANNER_MODEL`` (default ``gpt-4o-mini``).
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        *,
        temperature: float = 0.2,
    ):
        # Keys read from files often end in a newline, which is illegal in a header.
        self.api_key = (api_key or os.environ.get("PLANNER_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("PLANNER_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.model = model or os.environ.get("PLANNER_MODEL", "gpt-4o-mini")
        self.temperature = temperature

    @classmethod
    def from_env(cls) -> "HttpLLMProvider | None":
        """Return a provider when ``PLANNER_API_KEY`` is set, otherwise None (offline mode)."""
        load_env()
        if not os.environ.get("PLANNER_API_KEY", "").strip():
            return None
        return cls()

    def generate_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout: float | None = None
    ) -> dict[str, Any]:
        if not self.api_key:
            raise LLMError("PLANNER_API_KEY is not set")
        if not (self.api_key.isascii() and self.api_key.isprintable()):
            # Checked here because http.client quotes the whole header, key included, in its error.
            raise LLMError("PLANNER_API_KEY contains characters that are not allowed in a header")
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "scene",
                    "strict": True,
                    "schema": provider_schema(schema),
                },
            },
        }
        effective_timeout = 30 if timeout is None else timeout
        try:
            request = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "content-type": "application/json",
                    "authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            body = _within(effective_timeout, lambda: _open_json(request, effective_timeout))
        except (
            http.client.HTTPException,
            urllib.error.URLError,
            TimeoutError,
            OSError,
            RecursionError,
            ValueError,
        ) as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc

        try:
            content = body["choices"][0]["message"]["content"]
            result = strip_nulls(json.loads(content) if isinstance(content, str) else content)
        except (KeyError, IndexError, RecursionError, TypeError, ValueError) as exc:
            raise LLMError(f"LLM returned an unexpected body: {exc}") from exc
        if not isinstance(result, dict):
            raise LLMError("LLM response was not a JSON object")
        return result


ResponseFn = Callable[[str, str, dict[str, Any]], dict[str, Any]]
