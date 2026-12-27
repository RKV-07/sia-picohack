"""Local asset cache shared by the Tripo and TTS providers.

Cache keys (docs/architecture/assets-voice.md):

- props: normalized slug -> ``tripo_<slug>.glb``; never generate the same slug twice
- narration: ``sha256(voice + "\\n" + text)`` -> ``tts_<hash>.mp3``

A cache hit is enough to serve an asset with no API key, which is what makes showcase scenes work
offline.
"""
from __future__ import annotations

import hashlib
import os
import re
import urllib.error
import uuid
from pathlib import Path

# service/src/sia_service/cache.py -> parents[2] is service/.
_SERVICE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = _SERVICE_DIR / ".cache"
_DEFAULT_SHOWCASE_DIR = _SERVICE_DIR / "showcase"
_SAFE = re.compile(r"[^A-Za-z0-9_-]+")


def cache_dir() -> Path:
    """``SIA_CACHE_DIR`` -> ``SIA_SHOWCASE_DIR`` -> ``service/.cache``."""
    for var in ("SIA_CACHE_DIR", "SIA_SHOWCASE_DIR"):
        value = os.environ.get(var)
        if value:
            return Path(value).expanduser()
    if _DEFAULT_SHOWCASE_DIR.is_dir() and any(_DEFAULT_SHOWCASE_DIR.iterdir()):
        return _DEFAULT_SHOWCASE_DIR
    return DEFAULT_CACHE_DIR


def slug_part(slug: str) -> str:
    """``tripo:brass_elevator`` -> ``brass_elevator``."""
    return _SAFE.sub("_", slug.split(":", 1)[-1])


def tripo_filename(slug: str) -> str:
    return f"tripo_{slug_part(slug)}.glb"


def tts_filename(voice: str, text: str) -> str:
    digest = hashlib.sha256(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
    return f"tts_{digest}.mp3"


def asset_url(filename: str) -> str:
    """Public URL for a cached file, served by the service at ``/assets/<filename>``."""
    base = os.environ.get("SIA_PUBLIC_BASE_URL", "").rstrip("/")
    return f"{base}/assets/{filename}"


def failure_reason(exc: Exception) -> str:
    """Short reason for logs. Leaves out the message, which can quote the API key."""
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    return type(exc).__name__


class DiskCache:
    """Small file cache under one directory; empty or missing files count as misses."""

    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root is not None else cache_dir()

    def path(self, filename: str) -> Path:
        return self.root / filename

    def get(self, filename: str) -> Path | None:
        path = self.path(filename)
        try:
            if path.is_file() and path.stat().st_size > 0:
                return path
        except OSError:
            return None
        return None

    def put(self, filename: str, data: bytes) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.path(filename)
        # Write to a temporary file first, so an interrupted write is never served as a cache hit.
        partial = self.path(f".{uuid.uuid4().hex}.tmp")
        try:
            partial.write_bytes(data)
            os.replace(partial, path)
        finally:
            partial.unlink(missing_ok=True)
        return path
