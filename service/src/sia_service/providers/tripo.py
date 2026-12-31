"""Tripo prop provider: cache-first, remote generation on a miss.

Props are decoration, never meaning: an unresolved slug is simply omitted, so the client draws a
primitive placeholder. A cache hit needs no API key (offline showcase).
"""
from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from typing import Any, Protocol, runtime_checkable

from ..cache import DiskCache, asset_url, failure_reason, tripo_filename

log = logging.getLogger("sia_service")

DEFAULT_TRIPO_BASE_URL = "https://api.tripo3d.ai/v2/openapi"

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

    def generate(self, slug: str) -> bytes:
        """Generate a GLB for ``slug`` (``tripo:brass_elevator``) and return its bytes."""
        if not self.api_key:
            raise RuntimeError("TRIPO_API_KEY is not set")
        prompt = slug.split(":", 1)[-1].replace("_", " ")
        task = self._request("POST", "/task", {"type": "text_to_model", "prompt": prompt})
        task_id = (task.get("data") or {}).get("task_id")
        if not task_id:
            raise RuntimeError(f"Tripo did not return a task_id: {task}")
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            status = self._request("GET", f"/task/{task_id}")
            data = status.get("data") or {}
            state = data.get("status")
            if state == "success":
                glb_url = ((data.get("output") or {}).get("pbr_model") or data.get("model_url"))
                if not glb_url:
                    raise RuntimeError("Tripo finished without a model URL")
                with urllib.request.urlopen(glb_url, timeout=60) as response:
                    return response.read()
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
