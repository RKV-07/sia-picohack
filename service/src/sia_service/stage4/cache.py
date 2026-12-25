"""On-disk cache for generated props (GLB) and narration clips (MP3)."""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from pathlib import Path

from .. import paths

_NAME = re.compile(r"[a-z0-9_-]+")


def audio_key(voice: str, say: str) -> str:
    """Key for one narration line. Voice ids are case-sensitive; whitespace in `say` is not."""
    text = " ".join(say.split())
    return hashlib.sha256(f"{voice}\0{text}".encode("utf-8")).hexdigest()


def _safe_name(name: str) -> str:
    normalized = name.lower()
    if not _NAME.fullmatch(normalized):
        raise ValueError(f"unsafe asset name {name!r}")
    return normalized


class AssetCache:
    def __init__(self, root: Path) -> None:
        self.root = root

    @classmethod
    def from_env(cls) -> AssetCache:
        override = os.environ.get("SIA_ASSET_CACHE_DIR")
        if override:
            return cls(Path(override).expanduser().resolve())
        return cls(paths.repo_root() / ".cache" / "assets")

    def prop_path(self, slug: str) -> Path:
        return self.root / "props" / f"{_safe_name(slug)}.glb"

    def audio_path(self, key: str) -> Path:
        return self.root / "audio" / f"{_safe_name(key)}.mp3"

    @staticmethod
    def has(path: Path) -> bool:
        """An empty file is a failed write, not an asset."""
        return path.is_file() and path.stat().st_size > 0

    @staticmethod
    def write(path: Path, data: bytes) -> None:
        """Write then rename, so a reader never sees half a file."""
        if not data:
            raise ValueError("refusing to cache an empty asset")
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
