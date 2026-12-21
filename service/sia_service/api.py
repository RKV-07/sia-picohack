"""Optional FastAPI HTTP transport exposing GET /health, GET /templates, POST /scenes."""

from __future__ import annotations

from typing import Any

from .config import Settings
from .models import DSL_VERSION, SceneRequest
from .orchestrator import SceneOrchestrator


def create_app(settings: Settings | None = None) -> Any:
    """Create the FastAPI app lazily so core modules stay stdlib-only."""
    try:
        from fastapi import FastAPI  # type: ignore[import-not-found]
        from pydantic import BaseModel, Field  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Optional API dependencies are not installed. "
            "Install with: pip install -e 'service/[api]'"
        ) from exc

    resolved = Settings.from_env() if settings is None else settings
    orchestrator = SceneOrchestrator.from_settings(resolved)

    class ScenePayload(BaseModel):
        prompt: str = Field(..., min_length=1, max_length=2000)
        preferred_template: str | None = None
        source_type: str = Field(default="text", pattern="^(text|photo|file)$")

    app = FastAPI(title="Step Inside the Answer — Generation Service", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "dsl_version": DSL_VERSION,
            "templates": len(orchestrator.registry.list_manifests()),
            "planner_mode": resolved.planner_mode,
        }

    @app.get("/templates")
    def list_templates() -> list[dict[str, Any]]:
        return [manifest.summary() for manifest in orchestrator.registry.list_manifests()]

    @app.post("/scenes")
    def create_scene(payload: ScenePayload) -> dict[str, Any]:
        request = SceneRequest(
            prompt=payload.prompt,
            preferred_template=payload.preferred_template,
            source_type=payload.source_type,  # type: ignore[arg-type]
        )
        return orchestrator.generate(request).to_dict()

    return app
