"""Tripo prop provider interface (stage 4, W3 — out of scope here).

Props are decoration, never meaning: the default returns no assets so scenes stay valid with
primitives only.
"""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TripoProvider(Protocol):
    def resolve(self, prop_slugs: list[str]) -> dict[str, str]:
        """Map ``prop`` slug -> asset URL; unknown or failed slugs are omitted."""
        ...


class NullTripo:
    """Offline default: every prop renders as a primitive placeholder."""

    def resolve(self, prop_slugs: list[str]) -> dict[str, str]:
        return {}
