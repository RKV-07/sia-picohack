"""TTS narration synthesis and deterministic caching (stage 4)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Protocol


def cache_key(voice: str, text: str) -> str:
    """Deterministic SHA-256 cache key for a voice + normalized narration line."""
    normalized_voice = voice.strip().lower()
    normalized_text = " ".join(text.split())
    digest = hashlib.sha256(f"{normalized_voice}:{normalized_text}".encode("utf-8")).hexdigest()
    return digest[:24]


class VoiceSynthesizer(Protocol):
    """Returns an audio URI for one station's narration line."""

    def synthesize(self, say: str, voice: str) -> str: ...


class CachedVoiceSynthesizer:
    """Checks local pre-rendered showcase audio before returning a stub URI offline."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.cache_dir = cache_dir

    def synthesize(self, say: str, voice: str) -> str:
        key = cache_key(voice, say)
        if self.cache_dir is not None:
            cached = self.cache_dir / "audio" / f"{key}.mp3"
            if cached.is_file():
                return cached.as_uri()
        return f"audio://stub/{key}.mp3"
