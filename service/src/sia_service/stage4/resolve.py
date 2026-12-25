"""Build the envelope's `assets` map for a scene that already passed validation."""
from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .cache import AssetCache, audio_key
from .providers import PropProvider, VoiceProvider

log = logging.getLogger("sia_service.stage4")

DEFAULT_BASE_URL = "http://localhost:8000"
DEFAULT_VOICE = "default"


@dataclass(frozen=True)
class AssetSlot:
    """One asset a scene wants: its envelope key, cache file, and generator input."""

    ref: str
    kind: str  # "props" or "audio", also the URL segment
    path: Path
    source: str  # prop slug or narration text


def scene_slots(scene: dict[str, Any], cache: AssetCache, voice: str) -> Iterator[AssetSlot]:
    """`lib:` props ship inside the client, so they have no slot."""
    seen: set[str] = set()
    for index, station in enumerate(scene["stations"]):
        prop = station.get("prop") or ""
        if prop.startswith("tripo:") and prop not in seen:
            seen.add(prop)
            slug = prop.removeprefix("tripo:").lower()
            try:
                path = cache.prop_path(slug)
            except ValueError as exc:
                log.warning("skipping prop: %s", exc)
            else:
                yield AssetSlot(prop, "props", path, slug)
        say = " ".join(station["say"].split())
        yield AssetSlot(f"audio:{index}", "audio", cache.audio_path(audio_key(voice, say)), say)


def resolve_voice(voice: str | None) -> str:
    return voice or os.environ.get("SIA_TTS_VOICE") or DEFAULT_VOICE


def lookup_assets(
    scene: dict[str, Any],
    cache: AssetCache | None = None,
    base_url: str | None = None,
    voice: str | None = None,
) -> dict[str, str]:
    """URLs of the assets already cached. Never generates; missing assets are left out."""
    cache = cache or AssetCache.from_env()
    base = (base_url or os.environ.get("SIA_PUBLIC_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    return {
        slot.ref: f"{base}/assets/{slot.kind}/{slot.path.name}"
        for slot in scene_slots(scene, cache, resolve_voice(voice))
        if cache.has(slot.path)
    }


def prepare_assets(
    scene: dict[str, Any],
    props: PropProvider | None = None,
    voices: VoiceProvider | None = None,
    cache: AssetCache | None = None,
    base_url: str | None = None,
    voice: str | None = None,
) -> dict[str, str]:
    """Generate whatever is missing, then look up. A failure costs one asset, not the scene."""
    cache = cache or AssetCache.from_env()
    voice = resolve_voice(voice)
    attempted: set[Path] = set()
    for slot in scene_slots(scene, cache, voice):
        provider = props if slot.kind == "props" else voices
        if provider is None or slot.path in attempted or cache.has(slot.path):
            continue
        attempted.add(slot.path)
        try:
            if slot.kind == "props":
                data = props.generate_prop(slot.source)
            else:
                data = voices.synthesize(slot.source, voice)
            cache.write(slot.path, data)
        except Exception as exc:  # any provider or disk error: placeholder instead
            log.warning("could not prepare %s: %s", slot.ref, exc)
    return lookup_assets(scene, cache, base_url, voice)
