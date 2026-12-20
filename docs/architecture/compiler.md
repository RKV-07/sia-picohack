# Scene compiler (client)

Stages 5–6. Kotlin, on the PICO Spatial SDK. Deterministic: same `scene.json` → same scene.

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

Use fixture `scene.json` files from the exemplar pool. The client should never need the generation
service running to develop or demo a curated scene.

## Open questions

- [ ] Template geometry format: authored in code, or loaded from glTF scenes with named anchor nodes?
- [ ] Locomotion between stations at life size: teleport to station, or guided glide?
