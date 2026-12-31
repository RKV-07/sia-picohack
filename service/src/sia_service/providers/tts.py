"""TTS narration provider: one clip per station, cache-first (offline showcase).

Cache key: ``hash(voice + text)``. A cache hit needs no API key.
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Protocol, runtime_checkable

from ..cache import DiskCache, asset_url, failure_reason, tts_filename

log = logging.getLogger("sia_service")

DEFAULT_TTS_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TTS_MODEL = "tts-1"
DEFAULT_TTS_VOICE = "alloy"

# Marker for "build the remote client from env when its key is set". Pass ``remote=None`` to
# construct a cache-only provider explicitly.
_AUTO = object()


@runtime_checkable
class TTSProvider(Protocol):
    def synthesize(self, lines: list[str]) -> dict[str, str]:
        """Map ``audio:<station index>`` -> audio URL; omitted when unavailable."""
        ...


class NullTTS:
    """Offline default: no audio."""

    def synthesize(self, lines: list[str]) -> dict[str, str]:
        return {}


class TTSRemote:
    """OpenAI-compatible ``/audio/speech`` client returning MP3 bytes."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ):
        self.api_key = (api_key or os.environ.get("TTS_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("TTS_BASE_URL", DEFAULT_TTS_BASE_URL)).rstrip("/")
        self.model = model or os.environ.get("TTS_MODEL", DEFAULT_TTS_MODEL)

    def speak(self, text: str, voice: str) -> bytes:
        if not self.api_key:
            raise RuntimeError("TTS_API_KEY is not set")
        payload = {"model": self.model, "voice": voice, "input": text, "response_format": "mp3"}
        request = urllib.request.Request(
            f"{self.base_url}/audio/speech",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "authorization": f"Bearer {self.api_key}",
                "content-type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()


class CachedTTSProvider:
    """Cache-first TTS provider: a hit needs no key; a miss calls ``remote`` if present."""

    def __init__(
        self,
        cache: DiskCache | None = None,
        remote: TTSRemote | None | object = _AUTO,
        voice: str | None = None,
    ):
        self.cache = cache or DiskCache()
        self.voice = voice or os.environ.get("TTS_VOICE", DEFAULT_TTS_VOICE)
        if remote is _AUTO:
            remote = TTSRemote() if os.environ.get("TTS_API_KEY", "").strip() else None
        self.remote = remote

    @classmethod
    def from_env(cls) -> "CachedTTSProvider":
        """Cache-first provider that may call the remote TTS service on a miss (offline build)."""
        return cls()

    @classmethod
    def from_cache(cls) -> "CachedTTSProvider":
        """Cache-only provider: never calls the remote service (safe inside a request)."""
        return cls(remote=None)

    def synthesize(self, lines: list[str]) -> dict[str, str]:
        clips: dict[str, str] = {}
        for i, line in enumerate(lines):
            if not isinstance(line, str) or not line.strip():
                continue
            filename = tts_filename(self.voice, line)
            if self.cache.get(filename):
                clips[f"audio:{i}"] = asset_url(filename)
                continue
            if self.remote is None:
                continue
            try:
                data = self.remote.speak(line, self.voice)
                if data:
                    self.cache.put(filename, data)
            except Exception as exc:  # noqa: BLE001 - captions still carry the text
                log.warning("no narration for line %d: %s", i, failure_reason(exc))
                continue
            if data:
                clips[f"audio:{i}"] = asset_url(filename)
            else:
                log.warning("no narration for line %d: empty reply", i)
        return clips
