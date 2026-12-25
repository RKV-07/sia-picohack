"""TTS narration provider: one clip per station, cache-first (offline showcase).

Cache key: ``hash(voice + text)``. A cache hit needs no API key.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol, runtime_checkable

from ..cache import DiskCache, asset_url, tts_filename

DEFAULT_TTS_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TTS_MODEL = "tts-1"
DEFAULT_TTS_VOICE = "alloy"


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
        self.api_key = api_key or os.environ.get("TTS_API_KEY", "")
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
        remote: TTSRemote | None = None,
        voice: str | None = None,
    ):
        self.cache = cache or DiskCache()
        self.voice = voice or os.environ.get("TTS_VOICE", DEFAULT_TTS_VOICE)
        self.remote = remote if remote is not None else (TTSRemote() if os.environ.get("TTS_API_KEY") else None)

    @classmethod
    def from_env(cls) -> "CachedTTSProvider":
        return cls()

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
            except Exception:  # noqa: BLE001 - captions still carry the text
                continue
            if data:
                self.cache.put(filename, data)
                clips[f"audio:{i}"] = asset_url(filename)
        return clips
