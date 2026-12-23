"""FastAPI app: GET /health, POST /scenes."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .orchestrator import generate_scene
from .providers.llm import HttpLLMProvider
from .scenes import FixtureError

log = logging.getLogger("sia_service")

app = FastAPI(title="Step Inside the Answer: generation service", version="0.1.0")

_llm_provider: object | None = None
_llm_configured = False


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


class SceneRequest(BaseModel):
    """Planner input. The body itself is optional."""

    prompt: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/scenes")
def create_scene(request: SceneRequest | None = None):
    prompt = request.prompt if request is not None else None
    try:
        envelope, _trace = generate_scene(prompt, _llm())
        return envelope
    except FixtureError as exc:
        log.error("scene fixture unavailable: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "scene_unavailable", "detail": str(exc)},
        )
