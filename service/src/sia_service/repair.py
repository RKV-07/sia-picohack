"""Retry once with the template brief, original output and structured validation errors."""
from __future__ import annotations

import json
from typing import Any

from .planner import SCENE_RULES, _template_brief
from .providers.llm import LLMError, LLMProvider
from .validation import ValidationError, load_schema

REPAIR_SYSTEM = (
    "You fix a 3D explainer scene so it passes validation. Return the corrected JSON object only, "
    "same schema, no commentary. Fix every listed error and keep the concept and narration "
    "faithful to the original prompt. The error list can be incomplete, so check the whole scene "
    f"against the rules too. {SCENE_RULES} "
    "prop is optional: keep valid props, remove invalid ones and do not add new ones."
)


def build_repair_prompt(
    prompt: str, template: str, original: dict[str, Any], errors: list[ValidationError]
) -> str:
    error_lines = "\n".join(f"- [{e.code}] {e.path}: {e.message}" for e in errors)
    return (
        f"User prompt: {prompt}\n"
        f"Template:\n{_template_brief(template)}\n\n"
        f"Original output:\n{json.dumps(original, ensure_ascii=False)}\n\n"
        f"Validation errors to fix:\n{error_lines}\n\n"
        "Return the corrected scene JSON."
    )


def repair_scene(
    prompt: str,
    template: str,
    original: dict[str, Any],
    errors: list[ValidationError],
    llm: LLMProvider,
    *,
    timeout: float | None = 30,
) -> dict[str, Any]:
    """Exactly one retry. Raises LLMError on provider failure."""
    schema = load_schema()
    user = build_repair_prompt(prompt, template, original, errors)
    result = llm.generate_json(REPAIR_SYSTEM, user, schema, timeout=timeout)
    if not isinstance(result, dict):
        raise LLMError("repair response was not a JSON object")
    return result
