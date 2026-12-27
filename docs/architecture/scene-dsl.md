# Scene DSL

The scene DSL is the **single contract** between the generation service and the PICO client.
Changing it is a team decision: open a `type:decision` issue first.

!!! info "Status: v0 draft. Freeze target: end of W1 (Dec 22)"

## Example (Stack Tower)

```json
{
  "dsl_version": "0",
  "template": "stack_tower",
  "concept": "Recursion: fact(4)",
  "stations": [
    { "anchor": "floor_1", "label": "fact(4) calls fact(3)",
      "prop": "tripo:brass_elevator", "say": "Each call adds a floor." },
    { "anchor": "floor_2", "label": "fact(3) calls fact(2)",
      "say": "Another call, another floor." },
    { "anchor": "floor_3", "label": "fact(2) calls fact(1)",
      "say": "We are almost at the top." },
    { "anchor": "roof", "label": "Base case: fact(1) = 1",
      "say": "Now the answers flow down." }
  ],
  "tour": { "seconds": 30, "path": "ascend_then_descend" }
}
```

## Fields

| Field | Type | Rule |
|---|---|---|
| `dsl_version` | string | `"0"` for now. Client rejects unknown major versions. |
| `template` | enum | One of the 8 [template ids](../overview/scope.md#the-8-templates). |
| `concept` | string | Human-readable title, shown on the map panel and video title card. |
| `stations` | array | **1–6** items, in route order. |
| `stations[].anchor` | string | Must be an anchor the template defines (e.g. `floor_1…floor_5`, `roof`). Unique per scene. |
| `stations[].label` | string | **≤ 40 characters.** Shown on gaze and in captions. |
| `stations[].say` | string | **≤ 25 words.** Narration line, sent to TTS. |
| `stations[].prop` | string? | Optional. `tripo:<slug>` (generated) or `lib:<slug>` (built-in). Props are decoration, never meaning. |
| `tour.seconds` | int | Fixed at `30` in v0. |
| `tour.path` | enum | A camera path the template defines (e.g. `ascend_then_descend`). |

## Template manifest

Each template ships a manifest the validator and compiler both read, so the rules live in one place:

```json
{
  "id": "stack_tower",
  "anchors": ["floor_1", "floor_2", "floor_3", "floor_4", "floor_5", "roof"],
  "required_anchors": ["roof"],
  "tour_paths": ["ascend_then_descend"],
  "max_stations": 6
}
```

The real manifest (`schema/templates/stack_tower.manifest.json`) adds `name`, `dsl_version`,
`anchor_definitions` (per-anchor `order`, `kind`, `position`, `size` in metres, so the client
lays out the geometry from the same file) and `tour_path_definitions`.

The JSON Schema is `schema/scene.schema.json`. It enforces everything in the table above except the
rules that need the manifest (anchor exists / unique / required, `tour.path`, `max_stations`), which
the validator checks separately. `say` is limited to 25 whitespace-separated words, with no backticks.

## Response envelope (service → client)

```json
{
  "scene": { "...": "the DSL document above" },
  "assets": {
    "tripo:brass_elevator": "https://…/brass_elevator.glb",
    "audio:0": "https://…/station_0.mp3"
  },
  "source": "generated | repaired | fallback",
  "trace_id": "…"
}
```

`source` lets the client and our telemetry tell how often the fallback fires. Asset URLs may be
absolute (`https://…`) or relative to the service origin (`/assets/<file>`); clients resolve
relative URLs against the base URL they called `POST /scenes` on.

## Open questions

- [x] Where do the JSON Schema and template manifests live so both Python and Kotlin read the same files? In `/schema` at the repo root; gold scenes in `/fixtures`.
- [ ] Per-station highlight state (e.g. which half of Halving Hall is dimmed): template-specific `params` object?
- [ ] Do we need per-station duration hints for the Tour Director, or derive from narration length?
