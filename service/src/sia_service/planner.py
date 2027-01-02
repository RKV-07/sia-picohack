"""Planner: LLM call with JSON-schema-constrained output, grounded in RAG results.

See docs/architecture/planner.md. The LLM never writes free-form code; it fills the template
slots defined by schema/scene.schema.json and the template manifest.
"""
from __future__ import annotations

import json
from typing import Any

from .providers.llm import LLMError, LLMProvider
from .rag import get_exemplars, get_template_manifest, list_props, search_concepts
from .validation import load_schema

# Shared with repair.py, so the one retry follows the same limits as the first attempt.
SCENE_RULES = (
    "Rules: 1 to max_stations stations in route order; every anchor must be one of the template's "
    "anchors and appear at most once; every required anchor must be present; label <= 40 characters; "
    "say <= 25 words of plain English narration with no markdown or backticks; tour.seconds is 30; "
    "tour.path must be one of the template's tour paths."
)

SYSTEM = (
    "You fill the slots of a 3D explainer template. Reply with one JSON object that matches the "
    "scene DSL exactly: dsl_version, template, concept, stations, tour. "
    f"{SCENE_RULES} "
    "prop is optional and must be one of the listed cached props. "
    "Use only the provided template facts; do not invent anchors."
)


def _template_brief(template: str) -> str:
    manifest = get_template_manifest(template)
    return json.dumps(
        {
            "id": manifest["id"],
            "name": manifest.get("name"),
            "metaphor": manifest.get("metaphor"),
            "anchors": manifest["anchors"],
            "required_anchors": manifest["required_anchors"],
            "tour_paths": manifest["tour_paths"],
            "max_stations": manifest["max_stations"],
            "anchor_definitions": {
                k: {"order": v["order"], "kind": v["kind"]}
                for k, v in manifest.get("anchor_definitions", {}).items()
            },
        },
        ensure_ascii=False,
    )


def build_user_prompt(prompt: str, template: str) -> str:
    """Assemble the grounding: template manifest + concepts + exemplars + props + the prompt."""
    concepts = search_concepts(prompt, template=template, k=3)
    exemplars = get_exemplars(template, k=1)
    props = list_props(template)
    parts = [
        f"Template:\n{_template_brief(template)}",
        "Concepts (use for factual grounding):\n"
        + "\n".join(f"- {c['title']}: {c['text']}" for c in concepts),
        "Gold example (match its structure):\n"
        + json.dumps(exemplars[0], ensure_ascii=False)
        if exemplars
        else "Gold example: (none)",
        "Cached props (optional, prefer these):\n"
        + ", ".join(p["slug"] for p in props),
        f"User prompt: {prompt}",
    ]
    return "\n\n".join(parts)


def plan_scene(prompt: str, template: str, llm: LLMProvider, *, timeout: float | None = 30) -> dict[str, Any]:
    """One schema-constrained LLM call. Raises LLMError on provider failure."""
    schema = load_schema()
    user = build_user_prompt(prompt, template)
    result = llm.generate_json(SYSTEM, user, schema, timeout=timeout)
    if not isinstance(result, dict):
        raise LLMError("planner response was not a JSON object")
    return result
