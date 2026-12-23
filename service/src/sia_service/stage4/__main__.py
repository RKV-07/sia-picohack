"""`python -m sia_service.stage4 status <scene.json>`: what is cached for a scene."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..validation import load_json, load_manifest, load_schema, schema_errors, validate_scene
from .cache import AssetCache
from .resolve import resolve_voice, scene_slots


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sia_service.stage4")
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status", help="list cached and missing assets for a scene")
    status.add_argument("scene", type=Path)
    status.add_argument("--voice", help="voice id (default: SIA_TTS_VOICE)")
    args = parser.parse_args(argv)

    try:
        scene = load_json(args.scene)
        schema = load_schema()
        errors = schema_errors(scene, schema)
        if not errors:
            errors = validate_scene(scene, schema, load_manifest(scene["template"]))
    except (OSError, ValueError) as exc:
        parser.error(f"cannot read scene: {exc}")
    if errors:
        parser.error(f"invalid scene: {'; '.join(errors)}")

    cache = AssetCache.from_env()
    missing = 0
    for slot in scene_slots(scene, cache, resolve_voice(args.voice)):
        cached = cache.has(slot.path)
        missing += not cached
        print(f"{'cached ' if cached else 'missing'}  {slot.ref}  {slot.path}")
    print(f"{missing} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
