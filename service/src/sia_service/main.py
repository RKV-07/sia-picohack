"""FastAPI app: GET /health, POST /scenes."""
from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from . import cache
from .orchestrator import generate_scene
from .providers.llm import HttpLLMProvider
from .providers.tripo import CachedTripoProvider
from .providers.tts import CachedTTSProvider
from .scenes import FixtureError

log = logging.getLogger("sia_service")

app = FastAPI(title="Step Inside the Answer: generation service", version="0.1.0")

_llm_provider: object | None = None
_llm_configured = False
_asset_providers: tuple[object, object] | None = None


def _llm():
    """Lazy provider: real HTTP client when PLANNER_API_KEY is set, otherwise None (fallback)."""
    global _llm_provider, _llm_configured
    if not _llm_configured:
        _llm_provider = HttpLLMProvider.from_env()
        _llm_configured = True
    return _llm_provider


def set_llm_provider(provider) -> None:
    """Test hook: inject a fake provider (or None to force the fallback path)."""
    global _llm_provider, _llm_configured
    _llm_provider = provider
    _llm_configured = True


def set_asset_providers(tripo=None, tts=None) -> None:
    """Test hook: inject fake Tripo/TTS providers (both None resets to the real cached ones)."""
    global _asset_providers
    _asset_providers = None if (tripo is None and tts is None) else (tripo, tts)


def _assets() -> tuple[object | None, object | None]:
    """Cached Tripo/TTS providers: cache hits work offline with no API key."""
    if _asset_providers is not None:
        return _asset_providers
    return CachedTripoProvider.from_env(), CachedTTSProvider.from_env()


class SceneRequest(BaseModel):
    """Planner input. The body itself is optional."""

    prompt: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/assets/{filename}")
def get_asset(filename: str):
    """Serve a cached prop GLB or narration MP3 so scene ``assets`` URLs resolve offline."""
    if "/" in filename or "\\" in filename or filename.startswith("."):
        raise HTTPException(status_code=404, detail="not found")
    path = cache.cache_dir() / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="not found")
    return FileResponse(path)


@app.post("/scenes")
def create_scene(request: SceneRequest | None = None):
    prompt = request.prompt if request is not None else None
    tripo, tts = _assets()
    try:
        envelope, _trace = generate_scene(prompt, _llm(), tripo=tripo, tts=tts)
        return envelope
    except FixtureError as exc:
        log.error("scene fixture unavailable: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "scene_unavailable", "detail": str(exc)},
        )
