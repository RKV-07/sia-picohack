"""In-process knowledge base for the planner agent (docs/architecture/planner.md).

Three collections, all kept small and curated:

- ``concepts``: correct explanations per concept family (grounding for label/say)
- ``exemplars``: the gold fixtures in ``fixtures/`` (few-shot examples + fallback pool)
- ``props``: cached prop slugs the planner may pick (zero-latency assets)

Search is deterministic token overlap so the demo and tests work offline; swap ``_score`` for
embeddings later without changing the tools.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .. import paths
from ..validation import load_manifest

_DATA_DIR = Path(__file__).resolve().parent / "data"

_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    """a an and are as at be by can do does for from how i in is it me of on or please
    tell that the this to what why with work works you your explain""".split()
)


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN.findall((text or "").lower()) if t not in _STOPWORDS}


def _score(query: str, text: str) -> float:
    """Share of query content words that appear in ``text`` (0..1)."""
    q = _tokens(query)
    if not q:
        return 0.0
    return len(q & _tokens(text)) / len(q)


def _load_collection(name: str) -> list[dict[str, Any]]:
    try:
        raw = (_DATA_DIR / f"{name}.json").read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError):
        return []
    items = data.get(name, []) if isinstance(data, dict) else []
    return [item for item in items if isinstance(item, dict)]


def concepts() -> list[dict[str, Any]]:
    """Curated concept notes: ``id``, ``template``, ``title``, ``text``."""
    return _load_collection("concepts")


def props() -> list[dict[str, Any]]:
    """Cached prop library entries: ``slug``, ``templates``, ``description``."""
    return _load_collection("props")


def exemplars(template: str | None = None) -> list[dict[str, Any]]:
    """Gold scenes from ``fixtures/``; filtered to ``template`` when given."""
    items: list[dict[str, Any]] = []
    for template_id in paths.FIXTURES_BY_TEMPLATE:
        if template is not None and template_id != template:
            continue
        try:
            scene = json.loads(paths.template_fixture_path(template_id).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(scene, dict) and scene.get("template") == template_id:
            items.append(scene)
    return items


def search_concepts(query: str, template: str | None = None, k: int = 3) -> list[dict[str, Any]]:
    """Hybrid search over ``concepts``: token overlap over title + text, optional template filter."""
    candidates = [
        c for c in concepts() if template is None or c.get("template") == template
    ]
    scored = [
        (_score(query, f"{c.get('title', '')} {c.get('text', '')}"), i, c)
        for i, c in enumerate(candidates)
    ]
    scored.sort(key=lambda row: (-row[0], row[1]))
    return [c for score, _, c in scored if score > 0][: max(0, k)]


def get_exemplars(template: str, k: int = 2) -> list[dict[str, Any]]:
    """Gold scenes for ``template``, at most ``k``."""
    return exemplars(template)[: max(0, k)]


def list_props(template: str | None = None) -> list[dict[str, Any]]:
    """Cached props the planner may choose; filtered to those valid for ``template``."""
    return [
        p for p in props() if template is None or template in (p.get("templates") or [])
    ]


def get_template_manifest(template: str) -> dict[str, Any]:
    """The template manifest (anchors, limits, tour paths) so the model knows its slots."""
    return load_manifest(template)
