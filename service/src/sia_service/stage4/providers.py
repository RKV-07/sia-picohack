"""Interfaces a real Tripo or TTS client must satisfy. Raise any exception on failure."""
from __future__ import annotations

from typing import Protocol


class PropProvider(Protocol):
    def generate_prop(self, slug: str) -> bytes:
        """Return GLB bytes for a normalized (lower-case) prop slug."""
        ...


class VoiceProvider(Protocol):
    def synthesize(self, text: str, voice: str) -> bytes:
        """Return MP3 bytes for one narration line."""
        ...
