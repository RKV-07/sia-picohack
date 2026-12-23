"""HTTP access to cached assets. Mount with `app.include_router(router)`."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from .cache import AssetCache

router = APIRouter(prefix="/assets", tags=["assets"])


def _send(cache: AssetCache, path: Path, media_type: str) -> FileResponse:
    if not cache.has(path):
        raise HTTPException(status_code=404, detail="asset not cached")
    return FileResponse(path, media_type=media_type)


@router.get("/props/{slug}.glb")
def get_prop(slug: str, cache: AssetCache = Depends(AssetCache.from_env)) -> FileResponse:
    try:
        path = cache.prop_path(slug)
    except ValueError:
        raise HTTPException(status_code=404, detail="asset not cached") from None
    return _send(cache, path, "model/gltf-binary")


@router.get("/audio/{key}.mp3")
def get_audio(key: str, cache: AssetCache = Depends(AssetCache.from_env)) -> FileResponse:
    try:
        path = cache.audio_path(key)
    except ValueError:
        raise HTTPException(status_code=404, detail="asset not cached") from None
    return _send(cache, path, "audio/mpeg")
