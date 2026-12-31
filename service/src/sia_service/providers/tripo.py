"""Tripo prop provider: cache-first, remote generation on a miss.

Props are decoration, never meaning: an unresolved slug is simply omitted, so the client draws a
primitive placeholder. A cache hit needs no API key (offline showcase).
"""
from __future__ import annotations

import http.client
import json
import logging
import os
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Protocol, TypeVar, runtime_checkable

from ..cache import DiskCache, asset_url, failure_reason, tripo_filename

log = logging.getLogger("sia_service")

DEFAULT_TRIPO_BASE_URL = "https://api.tripo3d.ai/v2/openapi"

# Where a finished task may put its model, best first (``base_model`` has no texture).
MODEL_FIELDS = ("pbr_model", "model", "base_model")

_T = TypeVar("_T")

# Marker for "build the remote client from env when its key is set". Pass ``remote=None`` to
# construct a cache-only provider explicitly.
_AUTO = object()


@runtime_checkable
class TripoProvider(Protocol):
    def resolve(self, prop_slugs: list[str]) -> dict[str, str]:
        """Map ``prop`` slug -> asset URL; unknown or failed slugs are omitted."""
        ...


class NullTripo:
    """Offline default: every prop renders as a primitive placeholder."""

    def resolve(self, prop_slugs: list[str]) -> dict[str, str]:
        return {}


def _is_temporary(exc: Exception) -> bool:
    """Whether asking again may work: rate limits, server errors and dropped connections."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in (408, 425, 429) or exc.code >= 500
    return True


def _model_url(data: dict[str, Any]) -> str | None:
    output = data.get("output") or {}
    return next((output[name] for name in MODEL_FIELDS if output.get(name)), None) or data.get("model_url")


class TripoRemote:
    """Minimal Tripo text-to-model client: submit, poll, download the GLB bytes."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        *,
        timeout: float = 120,
        poll_interval: float = 5.0,
    ):
        self.api_key = (api_key or os.environ.get("TRIPO_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("TRIPO_BASE_URL", DEFAULT_TRIPO_BASE_URL)).rstrip("/")
        self.timeout = timeout
        self.poll_interval = poll_interval

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={
                "authorization": f"Bearer {self.api_key}",
                "content-type": "application/json",
            },
            method=method,
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
        if not isinstance(body, dict):
            raise ValueError("unexpected Tripo response")
        return body

    def _keep_trying(self, call: Callable[[], _T], deadline: float) -> _T:
        """Repeat a read-only ``call`` after temporary errors, until ``deadline``."""
        while True:
            try:
                return call()
            except (OSError, http.client.HTTPException) as exc:  # URLError and timeouts are OSErrors
                if not _is_temporary(exc) or time.monotonic() + self.poll_interval >= deadline:
                    raise
            time.sleep(self.poll_interval)

    @staticmethod
    def _download(url: str) -> bytes:
        with urllib.request.urlopen(url, timeout=60) as response:
            return response.read()

    def generate(self, slug: str) -> bytes:
        """Generate a GLB for ``slug`` (``tripo:brass_elevator``) and return its bytes.

        The task is submitted once and never repeated, because each submission can cost credits.
        Only the status checks and the download are retried.
        """
        if not self.api_key:
            raise RuntimeError("TRIPO_API_KEY is not set")
        prompt = slug.split(":", 1)[-1].replace("_", " ")
        task = self._request("POST", "/task", {"type": "text_to_model", "prompt": prompt})
        task_id = (task.get("data") or {}).get("task_id")
        if not task_id:
            raise RuntimeError(f"Tripo did not return a task_id: {task}")
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            status = self._keep_trying(lambda: self._request("GET", f"/task/{task_id}"), deadline)
            data = status.get("data") or {}
            state = data.get("status")
            if state == "success":
                glb_url = _model_url(data)
                if not glb_url:
                    raise RuntimeError("Tripo finished without a model URL")
                return self._keep_trying(lambda: self._download(glb_url), deadline)
            if state in {"failed", "cancelled", "banned", "expired"}:
                raise RuntimeError(f"Tripo task {state}")
            if self.poll_interval:
                time.sleep(self.poll_interval)
        raise RuntimeError("Tripo task timed out")


class CachedTripoProvider:
    """Cache-first Tripo provider: a hit needs no key; a miss calls ``remote`` if present."""

    def __init__(self, cache: DiskCache | None = None, remote: TripoRemote | None | object = _AUTO):
        self.cache = cache or DiskCache()
        if remote is _AUTO:
            remote = TripoRemote() if os.environ.get("TRIPO_API_KEY", "").strip() else None
        self.remote = remote

    @classmethod
    def from_env(cls) -> "CachedTripoProvider":
        """Cache-first provider that may call the remote Tripo service on a miss (offline build)."""
        return cls()

    @classmethod
    def from_cache(cls) -> "CachedTripoProvider":
        """Cache-only provider: never calls the remote service (safe inside a request)."""
        return cls(remote=None)

    def resolve(self, prop_slugs: list[str]) -> dict[str, str]:
        resolved: dict[str, str] = {}
        for slug in prop_slugs:
            filename = tripo_filename(slug)
            if self.cache.get(filename):
                resolved[slug] = asset_url(filename)
                continue
            if self.remote is None:
                continue
            try:
                data = self.remote.generate(slug)
                if data:
                    self.cache.put(filename, data)
            except Exception as exc:  # noqa: BLE001 - props are decoration; fall back to a primitive
                log.warning("no prop for %s: %s", slug, failure_reason(exc))
                continue
            if data:
                resolved[slug] = asset_url(filename)
            else:
                log.warning("no prop for %s: empty reply", slug)
        return resolved
