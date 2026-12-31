# Assets & voice

Stage 4. Generates the only non-text assets: 3D props (Tripo) and narration (TTS).

## Props (Tripo)

!!! tip "Props are decoration, never meaning"
    A scene must be fully understandable with every prop replaced by a primitive. This is what makes
    Tripo latency and quota failures harmless.

- **Pre-generated library** of common props per template, cached and shipped.
- **Cache key:** normalized prop slug → GLB. Never generate the same slug twice.
- **Primitive first, hot-swap later:** the client renders a placeholder primitive immediately and swaps in the GLB when it arrives.
- Post-process: scale normalization and a polygon budget for emulator performance (numbers TBD).

## Narration (TTS)

- One audio clip per station from `say`.
- Cache key: hash(voice + text).
- Captions come from the same `say` text, so captions and audio never disagree.
- Showcase scenes ship with **pre-rendered audio** (offline demo during judging).

## Envelope `assets` map (implemented in `service/src/sia_service/assets.py`)

`resolve_assets(scene, tripo, tts)` fills the envelope `assets` object:

- `tripo:<slug>` → GLB URL, resolved through the Tripo provider. `lib:<slug>` props are built into
  the client and need no URL.
- `audio:<station index>` → narration clip URL, one per station.
- Missing or failed provider calls are skipped (props fall back to primitives, text stays the
  caption), so asset problems never fail a scene. With the default `NullTripo` / `NullTTS` the map
  is `{}`.
- Asset resolution is bounded by the orchestrator's remaining time budget and is counted in
  `latency_ms`; if a provider is still running when the budget runs out, the scene ships without
  asset links.

## Providers (implemented)

- `CachedTripoProvider` (`providers/tripo.py`): cache first (`tripo_<slug>.glb` in the asset cache),
  otherwise a remote Tripo text-to-model call when `TRIPO_API_KEY` is set; any failure is omitted.
  Status checks and the download are retried after temporary errors (HTTP 408, 425, 429, 5xx, dropped
  connections) within the time limit. The model itself is requested only once, to save credits.
- `CachedTTSProvider` (`providers/tts.py`): cache first (`tts_<hash>.mp3`, hash of voice + text),
  otherwise an OpenAI-compatible `/audio/speech` call when `TTS_API_KEY` is set.
- **Cache-only request path:** `POST /scenes` uses `CachedTripoProvider.from_cache()` and
  `CachedTTSProvider.from_cache()`, so it only links files already in the cache and never waits on
  remote generation. `scripts/build_showcase.py` uses the key-enabled `from_env()` providers to
  generate missing props/audio offline and fill the cache.
- `cache.py`: `DiskCache` under `SIA_CACHE_DIR` / `SIA_SHOWCASE_DIR` / `service/.cache`; URLs are
  `SIA_PUBLIC_BASE_URL + /assets/<file>` (relative `/assets/<file>` by default; the app resolves
  relative URLs against its service base URL). `GET /assets/<file>` serves the cache so showcase
  scenes work offline with no API key.
- `scripts/build_showcase.py` pre-populates the cache for the curated showcase scenes (with keys)
  and reuses the cache offline.

## Open questions

- [ ] TTS provider and voice.
- [ ] Do we stream audio per station as it finishes, so the scene becomes walkable before all voice is done?
