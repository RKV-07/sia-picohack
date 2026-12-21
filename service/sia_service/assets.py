"""3D prop resolution and caching (stage 4). Props are decoration, never meaning."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class AssetResolver(Protocol):
    """Maps a prop reference (tripo:<slug> or lib:<slug>) to a GLB or placeholder URI."""

    def resolve_prop(self, prop_ref: str) -> str: ...


class CachedAssetResolver:
    """Looks up cached GLBs locally and falls back to primitive placeholders offline."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.cache_dir = cache_dir

    def resolve_prop(self, prop_ref: str) -> str:
        prefix, slug = prop_ref.split(":", 1)
        normalized = slug.strip().lower()

        if prefix == "lib":
            return f"lib://{normalized}"

        if self.cache_dir is not None:
            cached = self.cache_dir / "props" / f"{normalized}.glb"
            if cached.is_file():
                return cached.as_uri()

        # Offline / uncached Tripo prop: client renders a primitive placeholder until GLB arrives.
        return f"primitive://{normalized}"
