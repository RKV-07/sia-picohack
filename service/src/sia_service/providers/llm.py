"""LLM providers: one interface, a real HTTP implementation and an offline fake."""
from __future__ import annotations

import http.client
import json
import os
import urllib.request
from typing import Any, Callable, Protocol, runtime_checkable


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


class HttpLLMProvider:
    """OpenAI-compatible chat-completions client with JSON-schema response format.

    Config comes from environment variables so keys never live in code or the APK:
    ``PLANNER_API_KEY`` (required), ``PLANNER_BASE_URL``, ``PLANNER_MODEL``.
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
                "json_schema": {"name": "scene", "strict": True, "schema": schema},
            },
        }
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
            with urllib.request.urlopen(request, timeout=timeout or 30) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (http.client.HTTPException, OSError, ValueError) as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc

        try:
            content = body["choices"][0]["message"]["content"]
            result = json.loads(content) if isinstance(content, str) else content
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError(f"LLM returned an unexpected body: {exc}") from exc
        if not isinstance(result, dict):
            raise LLMError("LLM response was not a JSON object")
        return result


ResponseFn = Callable[[str, str, dict[str, Any]], dict[str, Any]]
