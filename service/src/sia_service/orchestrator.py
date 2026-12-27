"""Agent loop: prompt -> route -> retrieve -> plan -> validate -> (repair x1) -> fallback.

See docs/architecture/planner.md and docs/architecture/validator.md. Enforces a step budget and a
wall-clock timeout, logs a ``trace_id`` for every request, and guarantees a valid scene.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from .assets import resolve_assets
from .fallback import pick_fallback
from .planner import plan_scene
from .providers.llm import LLMError, LLMProvider
from .providers.tripo import TripoProvider
from .providers.tts import TTSProvider
from .repair import repair_scene
from .router import OUT_OF_DOMAIN, W2_TEMPLATES, route
from .scenes import build_envelope
from .validation import load_manifest, load_schema, validate

log = logging.getLogger("sia_service.orchestrator")

MAX_STEPS = 8
TIMEOUT_SECONDS = 60.0


@dataclass
class Trace:
    trace_id: str
    prompt: str
    template: str | None = None
    source: str = "fallback"
    steps: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    latency_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "prompt": self.prompt,
            "template": self.template,
            "source": self.source,
            "steps": list(self.steps),
            "errors": list(self.errors),
            "latency_ms": self.latency_ms,
        }


def _remaining(deadline: float) -> float:
    return max(0.0, deadline - time.monotonic())


def _resolve_assets_within(
    scene: dict[str, Any], tripo: TripoProvider | None, tts: TTSProvider | None, deadline: float
) -> dict[str, str]:
    """Resolve asset links without letting them pass the request's wall-clock deadline.

    Assets are decoration: if a provider is slow, the scene still ships (with primitive props and
    text captions) and the late result is ignored.
    """
    remaining = _remaining(deadline)
    if remaining <= 0:
        return {}
    result: dict[str, Any] = {}

    def run() -> None:
        try:
            result["assets"] = resolve_assets(scene, tripo=tripo, tts=tts)
        except Exception as exc:  # noqa: BLE001 - assets must never fail a scene
            log.warning("asset resolution failed: %s", exc)

    worker = threading.Thread(target=run, name="sia-assets", daemon=True)
    worker.start()
    worker.join(remaining)
    if worker.is_alive():
        log.warning("asset resolution exceeded the time budget; serving the scene without assets")
        return {}
    return result.get("assets", {})


def generate_scene(
    prompt: str | None,
    llm: LLMProvider | None = None,
    *,
    timeout: float = TIMEOUT_SECONDS,
    max_steps: int = MAX_STEPS,
    tripo: TripoProvider | None = None,
    tts: TTSProvider | None = None,
) -> tuple[dict[str, Any], Trace]:
    """Return ``(envelope, trace)``. Never raises for bad prompts or provider failures."""
    started = time.monotonic()
    deadline = started + timeout
    text = (prompt or "").strip()
    trace = Trace(trace_id=uuid.uuid4().hex, prompt=text)

    def finish(scene: dict[str, Any], source: str) -> tuple[dict[str, Any], Trace]:
        trace.source = source
        assets = _resolve_assets_within(scene, tripo, tts, deadline)
        trace.latency_ms = int((time.monotonic() - started) * 1000)
        envelope = build_envelope(scene, source=source, assets=assets)
        envelope["trace_id"] = trace.trace_id
        log.info("scene generated %s", trace.to_dict())
        return envelope, trace

    def do_fallback(template: str | None, reason: str | None = None) -> tuple[dict[str, Any], Trace]:
        if reason:
            trace.errors.append(reason)
        trace.steps.append("fallback")
        return finish(pick_fallback(template, text), "fallback")

    if not text:
        trace.steps.append("empty_prompt")
        return do_fallback(None)
    if _remaining(deadline) <= 0:
        return do_fallback(None, "timeout before routing")
    if llm is None:
        trace.steps.append("no_llm")
        trace.template = route(text)  # keywords only
        return do_fallback(trace.template, "no LLM provider configured")

    trace.steps.append("route")
    template = route(text, llm, timeout=_remaining(deadline))
    trace.template = template
    if template not in W2_TEMPLATES:
        trace.steps.append("out_of_domain")
        return do_fallback(route(text))  # nearest topic by keywords, as with no LLM
    if len(trace.steps) >= max_steps or _remaining(deadline) <= 0:
        return do_fallback(template, "budget exceeded before planning")
    try:
        schema, manifest = load_schema(), load_manifest(template)
    except (OSError, ValueError) as exc:
        return do_fallback(template, f"template unavailable: {exc}")
    trace.steps.append("plan")
    try:
        scene = plan_scene(text, template, llm, timeout=_remaining(deadline))
    except LLMError as exc:
        return do_fallback(template, f"planner failed: {exc}")

    errors = validate(scene, schema, manifest)
    if not errors:
        trace.steps.append("validate_ok")
        return finish(scene, "generated")

    trace.steps.append("validate_failed")
    trace.errors.extend(f"[{e.code}] {e}" for e in errors)
    if len(trace.steps) >= max_steps or _remaining(deadline) <= 0:
        return do_fallback(template, "budget exceeded before repair")

    trace.steps.append("repair")
    try:
        repaired = repair_scene(text, template, scene, errors, llm, timeout=_remaining(deadline))
    except LLMError as exc:
        return do_fallback(template, f"repair failed: {exc}")

    repaired_errors = validate(repaired, schema, manifest)
    if not repaired_errors:
        trace.steps.append("repair_ok")
        return finish(repaired, "repaired")
    trace.errors.extend(f"[{e.code}] {e}" for e in repaired_errors)
    trace.steps.append("repair_failed")
    return do_fallback(template, "repaired scene still invalid")
