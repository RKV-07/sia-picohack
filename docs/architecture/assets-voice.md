# Assets & voice

Stage 4. Generates the only non-text assets: 3D props (Tripo) and narration (TTS).

**Runs in:** `service/` · **Owner:** `area:assets`, `area:voice` · **Code:** `service/sia_service/assets.py`, `voice.py`

## Props (Tripo)

!!! tip "Props are decoration, never meaning"
    A scene must be fully understandable with every prop replaced by a primitive. This is what makes
    Tripo latency and quota failures harmless.

- **Pre-generated library** of common props per template, cached and shipped.
- **Cache key:** normalized prop slug → `<cache_dir>/props/<slug>.glb`. Never generate the same slug twice.
- **URI conventions in current scaffold:** `lib://<slug>` for built-ins, file URI when a cached GLB exists, or `primitive://<slug>` when an uncached Tripo prop falls back to a placeholder.
- **Primitive first, hot-swap later:** the client renders a placeholder primitive immediately and swaps in the GLB when it arrives.
- Post-process: scale normalization and a polygon budget for emulator performance (numbers TBD).

## Narration (TTS)

- One audio clip per station from `say`, keyed in the response envelope as `audio:0`…`audio:5`.
- **Cache key:** first 24 hex chars of `SHA-256(lowercase(voice) + ":" + whitespace_collapsed(say))`.
- Uncached offline mode returns `audio://stub/<key>.mp3` so the full pipeline remains runnable without API keys.
- Captions come from the same `say` text, so captions and audio never disagree.
- Showcase scenes ship with **pre-rendered audio** (offline demo during judging).

## Open questions

- [ ] TTS provider and voice.
- [ ] Do we stream audio per station as it finishes, so the scene becomes walkable before all voice is done?

**Previous:** [Validator & fallbacks](validator.md) · **Next:** [Scene compiler (client)](compiler.md)
