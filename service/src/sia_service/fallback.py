"""Stage 3 fallback: pick the nearest curated scene. Always returns a valid scene.

See docs/architecture/validator.md. The curated fixtures in ``fixtures/`` are the fallback pool:
the same template if routing succeeded, otherwise the fixture whose concept/name/metaphor is
closest to the prompt (token overlap today, embeddings later behind :func:`similarity`).
"""
from __future__ import annotations

import copy
import re
from typing import Any

from . import paths
from .scenes import FixtureError, load_fallback_scene
from .validation import load_json, load_manifest, load_schema, validate_scene

DEFAULT_TEMPLATE = "stack_tower"

_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    """a an and are as at be by can do does for from how i in is it me of on or please
    tell that the this to what why with work works you your explain""".split()
)


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS}


def _searchable_text(scene: dict[str, Any], manifest: dict[str, Any]) -> str:
    """Text that represents a curated scene for similarity matching."""
    return " ".join(
        str(part)
        for part in (
            scene.get("concept", ""),
            manifest.get("name", ""),
            manifest.get("metaphor", ""),
            str(manifest.get("id", "")).replace("_", " "),
        )
    )


def similarity(prompt: str, scene: dict[str, Any], manifest: dict[str, Any]) -> float:
    """Fraction of prompt content words that appear in the scene's description (0..1).

    Deliberately dependency-free and deterministic; swap the body for embeddings later without
    changing callers.
    """
    prompt_tokens = _tokens(prompt or "")
    if not prompt_tokens:
        return 0.0
    doc_tokens = _tokens(_searchable_text(scene, manifest))
    return len(prompt_tokens & doc_tokens) / len(prompt_tokens)


def _curated_pool() -> list[tuple[str, dict[str, Any], dict[str, Any], dict[str, Any]]]:
    """(template_id, scene, manifest, schema) for every readable curated fixture."""
    try:
        schema = load_schema()
    except (OSError, ValueError):
        return []
    pool = []
    for template_id in paths.FIXTURES_BY_TEMPLATE:
        try:
            scene = load_json(paths.template_fixture_path(template_id))
            manifest = load_manifest(template_id)
        except (OSError, ValueError):
            continue
        if validate_scene(scene, schema, manifest):
            continue
        pool.append((template_id, scene, manifest, schema))
    return pool


def nearest_template(prompt: str | None) -> str:
    """Template id of the curated scene closest to ``prompt``; DEFAULT_TEMPLATE on ties/empty."""
    best_id: str | None = None
    best_score = 0.0
    for template_id, scene, manifest, _ in _curated_pool():
        score = similarity(prompt or "", scene, manifest)
        if score > best_score:
            best_id, best_score = template_id, score
    return best_id or DEFAULT_TEMPLATE


def pick_fallback(template_id: str | None = None, prompt: str | None = None) -> dict[str, Any]:
    """Return a validated curated scene.

    Order: the routed template's fixture, then the nearest fixture to the prompt, then the default
    showcase fixture, then any other. Broken or missing fixtures are skipped; raises FixtureError only if no
    curated scene is readable at all.
    """
    candidates: list[str] = []
    if template_id in paths.FIXTURES_BY_TEMPLATE:
        candidates.append(template_id)
    if prompt:
        candidates.append(nearest_template(prompt))
    candidates.append(DEFAULT_TEMPLATE)
    candidates.extend(paths.FIXTURES_BY_TEMPLATE)

    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        try:
            scene = load_fallback_scene(paths.template_fixture_path(candidate).name)
        except FixtureError:
            continue
        return copy.deepcopy(scene)
    raise FixtureError("no valid curated scene is available")
