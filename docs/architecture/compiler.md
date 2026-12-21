# Scene compiler (client)

Stages 5–6. Kotlin, on the PICO Spatial SDK. Deterministic: same `scene.json` → same scene.

**Runs in:** `client/` · **Owner:** `area:client` · **Contract:** `client/README.md`, `schema/`, `templates/`

!!! info "Contract placeholder"
    No PICO Spatial SDK code is stubbed yet. The PICO CLI Native Kotlin project drops into `client/`
    after the W1 emulator smoke test passes. Planned packages: `dsl`, `api`, `cache`, `compiler`,
    `interaction`, `tour`, `export`.

## Responsibilities

- Load the template's geometry (hand-authored; **not** generated).
- Map each station's `anchor` to a node in the template and attach: prop entity, label, narration clip.
- Build the **SpatialUI** panels (inside **PicoTheme**, no Material):
    - narration & caption panel
    - route-map panel (current station highlighted)
    - progress panel during generation (plan → props → voice)
- Input: gaze to inspect (reveal label), pinch to advance / replay / open details.
- Scale: tabletop diorama ↔ life size; diorama placed in passthrough first.

## Development without the backend

Use fixture `scene.json` files from `templates/<id>/exemplars/`. The client should never need the
generation service running to develop or demo a curated scene.

## Open questions

- [ ] Template geometry format: authored in code, or loaded from glTF scenes with named anchor nodes?
- [ ] Locomotion between stations at life size: teleport to station, or guided glide?

**Previous:** [Assets & voice](assets-voice.md) · **Next:** [Tour Director & export](tour-export.md)
