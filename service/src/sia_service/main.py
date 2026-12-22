"""FastAPI app: GET /health, POST /scenes."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .scenes import FixtureError, fallback_envelope

log = logging.getLogger("sia_service")

app = FastAPI(title="Step Inside the Answer: generation service", version="0.1.0")


class SceneRequest(BaseModel):
    """Planner input. Ignored until the planner lands; the body itself is optional."""

    prompt: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/scenes")
def create_scene(request: SceneRequest | None = None):
    try:
        return fallback_envelope()
    except FixtureError as exc:
        log.error("scene fixture unavailable: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "scene_unavailable", "detail": str(exc)},
        )
