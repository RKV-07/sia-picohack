# Scene compiler (client)

Stages 5–6. Kotlin, on the PICO Spatial SDK. The compiler is deterministic and template-agnostic:
the same `scene.json` and manifest always give the same scene, and no code branches on a template id.

## From manifest to scene

```mermaid
flowchart LR
  F[scene.json] --> L[SceneLoader<br/>parse + check]
  M[template manifest] --> L
  L --> S[SceneLayout<br/>one component per anchor]
  S --> FIT[SceneFit<br/>arrange, centre, scale]
  FIT --> R[CompiledScene<br/>PrimitiveCatalog + SDK entities]
```

Everything up to `SceneFit` lives in `:core` and runs on a plain JVM. `CompiledScene` in `:pico` is the
only part that touches SDK entities.

## How `anchor_definitions` are read

| Field | Meaning |
|---|---|
| `order` | Build order of the components |
| `kind` | Selects the primitive and its colour family |
| `position` | Centre `[x, y, z]` in template-local metres, y up |
| `size` | Box `[x, y, z]` the primitive fills; every value must be positive and finite |

Every anchor produces one component. An anchor that a station names is drawn as **current** (amber),
**visited** (blue) or **upcoming**; an anchor no station names is **unused** (dark).

## Bounds, centring and scale

1. A scene more than twice as deep (z) as it is wide (x) is a corridor. It is laid out so that
   increasing z runs left to right, and each part keeps facing the viewer. If parts would then touch,
   the whole corridor is turned 90° about the y axis instead. Halving Hall is laid out this way;
   Stack Tower and Room Network are not.
2. If more than half of a part is behind another one, every part is raised in proportion to its depth,
   like rows of seats, just enough to show it (at most 1 m per metre). This applies to Room Network,
   where `room_f` stands behind `room_c`.
3. The bounds are the minimum and maximum of `position ± size / 2` over all placed parts, on x, y and
   z. Their centre moves to the origin.
4. One uniform scale fits the scene into a view box of 0.32 × 0.36 × 0.32 content units, capped at
   0.25.

Empty input gives an empty scene. Components with a wrong number of values, non-finite numbers or a
non-positive size are skipped. A flat axis is ignored when the scale is chosen.

The view box is measured from PICO Emulator screenshots, so that a scene stays left of the caption text.
All three scenes were checked at this size in PICO Emulator 6.3.1.

## Anchor kind to primitive

`PrimitiveCatalog` in `:core` is the only mapping.

| Kind | Primitive | Upcoming colour |
|---|---|---|
| `floor` | cylinder | grey |
| `roof` | cylinder | red |
| `door` | cylinder | grey |
| `room` | cylinder | grey |
| any other | cylinder (default) | grey |

A cylinder has height `size.y` and radius `size.x / 2`, and is stretched along z by
`size.z / size.x`. A floor stays round; a door becomes a thin, slab-like shape. The cylinder is the
only primitive used because it is the only one this project has compiled against SDK 6.3.4.

## Asset discovery and loading

The Gradle task `syncSceneAssets` mirrors the shared files into the app assets on every build and
removes files that no longer exist:

| Source | App asset directory |
|---|---|
| `fixtures/*.json` | `fixtures/` |
| `schema/templates/*.manifest.json` | `templates/` |

`SceneBundle.list` returns the sorted scene files. `SceneBundle.load` takes a scene name (with or
without `.json`), reads the manifest named by the scene's `template`, and checks both. A missing,
unsafe or malformed file gives a message and never an exception.

## Screens

`AppFlow` in `:core` holds the navigation rules.

- **Prompt** → *Open offline showcase* → **scene picker** → **tour**.
- **Prompt** → an example prompt → **building** → **tour**, or an error with *Retry*.
- In the tour, *All scenes* returns to the picker and *New prompt* returns to the prompt panel.
- On the building screen, *Cancel* returns to the prompt panel and closes the HTTP connection. A late
  result is ignored. The service may still finish its own work.

The picker shows five scenes per page, titled with each scene's `concept`.

## Adding a template

No Kotlin change is needed.

1. Add `schema/templates/<id>.manifest.json` with `anchor_definitions`.
2. Add at least one scene, `fixtures/<id>.<name>.json`, with `"template": "<id>"`.
3. Rebuild. The scene appears in the picker.

The generation service also requires the id in the `template` enum of `schema/scene.schema.json`
(all 8 planned ids are already there). A new anchor kind is drawn with the default primitive.

## Current limits

- Halving Hall does not dim the discarded half: scene format v0 has no per-station highlight field.
  Doors that no station names are dark for the whole tour.
- Halving Hall is about 17 m long, so it is drawn much smaller than the other two scenes.
- Room connections are not drawn.
- Not implemented yet: route-map and progress panels, gaze and pinch gestures, props, narration
  audio, and life-size scale.

## Open questions

- [ ] Template geometry format: stay with manifest primitives, or load glTF scenes with named anchor nodes?
- [ ] Locomotion between stations at life size: teleport to station, or guided glide?
