"""TTS narration provider interface (stage 4, W4 — out of scope here).

The default returns no audio so the scene response carries ``assets: {}`` for now.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class TTSProvider(Protocol):
    def synthesize(self, lines: list[str]) -> dict[str, str]:
        """Map ``audio:<station index>`` -> audio URL; omitted when unavailable."""
        ...


class NullTTS:
    """Offline default: no audio."""

    def synthesize(self, lines: list[str]) -> dict[str, str]:
        return {}
