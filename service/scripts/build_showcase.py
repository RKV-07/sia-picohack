#!/usr/bin/env python3
"""Populate the offline asset cache for the curated showcase scenes.

With TRIPO_API_KEY / TTS_API_KEY set, missing props and narration are generated once and cached
under service/.cache (or SIA_SHOWCASE_DIR). Without keys, whatever is already cached is reused —
so showcase scenes keep working offline during judging.

Exits with 1 if a key is set but some assets are still missing; the reasons are logged.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sia_service import paths  # noqa: E402
from sia_service.assets import narration_lines, prop_slugs, resolve_assets  # noqa: E402
from sia_service.providers.llm import load_env  # noqa: E402
from sia_service.providers.tripo import CachedTripoProvider  # noqa: E402
from sia_service.providers.tts import CachedTTSProvider  # noqa: E402
from sia_service.validation import load_json, load_manifest, load_schema, validate_scene  # noqa: E402


def build_showcase() -> tuple[dict[str, dict[str, str]], int]:
    """Return the asset links per template and how many assets are still missing."""
    load_env()  # keys, voice and cache folder may be set in service/.env
    schema = load_schema()
    tripo = CachedTripoProvider.from_env()
    tts = CachedTTSProvider.from_env()
    result: dict[str, dict[str, str]] = {}
    missing = 0
    for template_id in paths.FIXTURES_BY_TEMPLATE:
        scene = load_json(paths.template_fixture_path(template_id))
        manifest = load_manifest(template_id)
        wanted = len(prop_slugs(scene)) + len(narration_lines(scene))
        errors = validate_scene(scene, schema, manifest)
        if errors:
            print(f"skip {template_id}: invalid fixture: {'; '.join(errors)}")
            missing += wanted
            continue
        result[template_id] = resolve_assets(scene, tripo=tripo, tts=tts)
        missing += wanted - len(result[template_id])
        print(f"{template_id}: {len(result[template_id])} of {wanted} assets")
    return result, missing


def main() -> int:
    _, missing = build_showcase()
    has_key = any(os.environ.get(name, "").strip() for name in ("TRIPO_API_KEY", "TTS_API_KEY"))
    if missing and not os.environ.get("TTS_API_KEY", "").strip():
        print("TTS_API_KEY is not set, so missing narration was not generated")
    return 1 if missing and has_key else 0


if __name__ == "__main__":
    sys.exit(main())
