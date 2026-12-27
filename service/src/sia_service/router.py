"""Prompt -> template id | out_of_domain (docs/architecture/planner.md).

Uses the LLM with a tiny JSON schema so the answer is constrained to the W2 template ids or
``out_of_domain``. Falls back to the deterministic keyword nearest-template heuristic when no LLM
is configured or the call fails.
"""
from __future__ import annotations

from typing import Any

from .providers.llm import LLMError, LLMProvider
from .rag import get_template_manifest

W2_TEMPLATES = ("stack_tower", "halving_hall", "room_network")
OUT_OF_DOMAIN = "out_of_domain"
ROUTER_TIMEOUT_SECONDS = 10.0

ROUTER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["template"],
    "properties": {
        "template": {"type": "string", "enum": [*W2_TEMPLATES, OUT_OF_DOMAIN]},
    },
}

_SYSTEM = (
    "You route a user's computer-science question to one 3D explainer template, or out_of_domain "
    "when it is not a CS & Algorithms concept in the launch domain. "
    "Templates: stack_tower (recursion, call stack, factorial, Fibonacci), "
    "halving_hall (binary search, sorted arrays), "
    "room_network (graph search, BFS, DFS, shortest path in an unweighted graph). "
    "Reply with JSON only."
)


def _describe_templates() -> str:
    lines = []
    for tid in W2_TEMPLATES:
        try:
            manifest = get_template_manifest(tid)
        except (OSError, ValueError):
            continue  # skip a damaged template, as _keyword_route does
        lines.append(f"- {tid} ({manifest.get('name')}): {manifest.get('metaphor')}")
    return "\n".join(lines)


def route(
    prompt: str, llm: LLMProvider | None = None, *, timeout: float = ROUTER_TIMEOUT_SECONDS
) -> str:
    """Return one of W2_TEMPLATES or OUT_OF_DOMAIN. Never raises."""
    text = (prompt or "").strip()
    if not text:
        return OUT_OF_DOMAIN
    if llm is None:
        return _keyword_route(text)

    user = f"{_describe_templates()}\n\nQuestion: {text}"
    try:
        result = llm.generate_json(_SYSTEM, user, ROUTER_SCHEMA, timeout=min(timeout, ROUTER_TIMEOUT_SECONDS))
    except LLMError:
        return _keyword_route(text)
    template = result.get("template")
    if template in W2_TEMPLATES or template == OUT_OF_DOMAIN:
        return template
    return _keyword_route(text)


def _keyword_route(prompt: str) -> str:
    """Deterministic offline fallback: nearest template if the prompt has a domain hit, else OOD."""
    from .fallback import similarity
    from .rag import concepts, exemplars
    from .validation import load_manifest

    best_tid, best = None, 0.0
    for tid in W2_TEMPLATES:
        try:
            manifest = load_manifest(tid)
        except (OSError, ValueError):
            continue  # skip a damaged template, as the fallback pool does
        scores = [similarity(prompt, scene, manifest) for scene in exemplars(tid)]
        for concept in concepts():
            if concept.get("template") == tid:
                text = f"{concept.get('title', '')} {concept.get('text', '')}"
                scores.append(similarity(prompt, {"concept": text}, {}))
        score = max(scores, default=0.0)
        if score > best:
            best_tid, best = tid, score
    return best_tid or OUT_OF_DOMAIN
