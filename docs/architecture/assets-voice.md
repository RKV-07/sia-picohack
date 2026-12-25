# Assets & voice

Stage 4. Generates the only non-text assets: 3D props (Tripo) and narration (TTS).

!!! info "Status"
    The cache, lookup and file routes exist in `service/src/sia_service/stage4/`. Real Tripo and TTS
    providers are not written yet, and `POST /scenes` still returns an empty `assets` map.

```mermaid
flowchart LR
  S[Validated scene] --> P[prepare_assets]
  P -- missing --> G[Tripo / TTS provider]
  G --> C[(Asset cache)]
  P -- cached --> C
  C --> M[assets map in the envelope]
  C --> R[GET /assets/...]
```

## What crosses the boundary

The [response envelope](scene-dsl.md#response-envelope-service-client) maps each asset to a URL:

| Key | Points to | When it is absent |
|---|---|---|
| `tripo:<slug>` | `/assets/props/<slug>.glb` | Client shows a placeholder primitive |
| `audio:<station index>` | `/assets/audio/<key>.mp3` | Client shows the caption only |

`lib:` props ship inside the client, so they never appear in the map. A provider failure is logged
and removes only that asset; the scene is still returned.

## Props (Tripo)

!!! tip "Props are decoration, never meaning"
    A scene must be fully understandable with every prop replaced by a primitive. This is what makes
    Tripo latency and quota failures harmless.

- **Pre-generated library** of common props per template, cached and shipped.
- **Cache key:** lower-case prop slug → GLB. Never generate the same slug twice.
- **Primitive first, hot-swap later:** the client renders a placeholder primitive immediately and swaps in the GLB when it arrives.
- Post-process: scale normalization and a polygon budget for emulator performance (numbers TBD).

## Narration (TTS)

- One audio clip per station from `say`.
- **Cache key:** SHA-256 of the exact voice id and the line, with whitespace collapsed. Voice ids are case-sensitive.
- Captions come from the same `say` text, so captions and audio never disagree.
- Showcase scenes ship with **pre-rendered audio** (offline demo during judging).

## Using it from the service

- `lookup_assets(scene)` only reads the cache, so it is safe inside a request.
- `prepare_assets(scene, props, voices)` generates what is missing first. It can be slow.
- `app.include_router(router)` from `sia_service.stage4.routes` serves the files.
- `python -m sia_service.stage4 status <scene.json>` lists what is cached or missing, for checking
  showcase scenes before an offline demo. It exits with 1 if anything is missing.

| Environment variable | Default | Purpose |
|---|---|---|
| `SIA_ASSET_CACHE_DIR` | `.cache/assets` in the repo | Where files are stored |
| `SIA_PUBLIC_BASE_URL` | `http://localhost:8000` | Start of every asset URL; must be reachable from the emulator |
| `SIA_TTS_VOICE` | `default` | Voice id passed to the TTS provider |

## Open questions

- [ ] TTS provider and voice.
- [ ] Do we stream audio per station as it finishes, so the scene becomes walkable before all voice is done?
