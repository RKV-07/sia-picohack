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

## Open questions

- [ ] TTS provider and voice.
- [ ] Do we stream audio per station as it finishes, so the scene becomes walkable before all voice is done?
