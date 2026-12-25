"""Stage 4 asset links: resolve prop and narration URLs for a scene's ``assets`` map.

See docs/architecture/scene-dsl.md ("Response envelope") and docs/architecture/assets-voice.md.

- Props are decoration, never meaning: ``lib:`` props are built into the client and need no URL;
  ``tripo:`` props are resolved through the Tripo provider (omitted when unavailable, so the client
  draws a primitive placeholder).
- Narration: one clip per station, keyed ``audio:<station index>``; captions stay the ``say`` text
  so text and audio never disagree.
- Provider failures never fail a scene: unresolved assets are simply left out.
"""
from __future__ import annotations

from typing import Any

from .providers.tripo import NullTripo, TripoProvider
from .providers.tts import NullTTS, TTSProvider


def prop_slugs(scene: dict[str, Any]) -> list[str]:
    """Unique ``tripo:`` prop slugs referenced by the scene's stations, in station order."""
    seen: set[str] = set()
    slugs: list[str] = []
    for station in scene.get("stations", []):
        prop = station.get("prop")
        if not isinstance(prop, str) or not prop.startswith("tripo:"):
            continue
        if prop not in seen:
            seen.add(prop)
            slugs.append(prop)
    return slugs


def narration_lines(scene: dict[str, Any]) -> list[str]:
    """The ``say`` line for each station, in station order."""
    return [s.get("say", "") for s in scene.get("stations", [])]


def resolve_assets(
    scene: dict[str, Any],
    tripo: TripoProvider | None = None,
    tts: TTSProvider | None = None,
) -> dict[str, str]:
    """Return the envelope ``assets`` map: prop slug -> GLB URL, ``audio:<i>`` -> clip URL."""
    assets: dict[str, str] = {}

    slugs = prop_slugs(scene)
    if slugs:
        provider = tripo or NullTripo()
        try:
            resolved = provider.resolve(slugs)
        except Exception:  # noqa: BLE001 - assets are best-effort, never fail the scene
            resolved = {}
        for slug in slugs:
            url = resolved.get(slug) if isinstance(resolved, dict) else None
            if isinstance(url, str) and url:
                assets[slug] = url

    lines = narration_lines(scene)
    if lines:
        voice = tts or NullTTS()
        try:
            clips = voice.synthesize(lines)
        except Exception:  # noqa: BLE001
            clips = {}
        if isinstance(clips, dict):
            for i in range(len(lines)):
                url = clips.get(f"audio:{i}")
                if isinstance(url, str) and url:
                    assets[f"audio:{i}"] = url

    return assets
