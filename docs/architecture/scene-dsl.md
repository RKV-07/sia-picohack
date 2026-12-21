# Scene DSL

The scene DSL is the **single contract** between the generation service and the PICO client.
Changing it is a team decision: open a `type:decision` issue first.

!!! info "Status: v0 draft. Freeze target: end of W1 (Dec 22)"
    Draft JSON Schemas are scaffolded in `schema/` (`scene-dsl-v0.schema.json`,
    `template-manifest.schema.json`, `response-envelope.schema.json`), with all 8 template
    manifests and curated exemplars under `templates/`.

## Example (Stack Tower)

Matches `templates/stack_tower/exemplars/factorial_4.json`:

```json
{
  "dsl_version": "0",
  "template": "stack_tower",
  "concept": "Recursion: fact(4)",
  "stations": [
    {
      "anchor": "floor_1",
      "label": "fact(4) calls fact(3)",
      "prop": "tripo:brass_elevator",
      "say": "Each recursive call adds a floor to the stack and waits here for the result from above."
    },
    {
      "anchor": "floor_2",
      "label": "fact(3) calls fact(2)",
      "prop": "lib:number_crate",
      "say": "The tower grows taller as fact(3) pauses its own multiplication and calls fact(2) one floor higher."
    },
    {
      "anchor": "floor_3",
      "label": "fact(2) calls fact(1)",
      "prop": "lib:number_crate",
      "say": "Every waiting frame stays intact on its own floor with its local value saved in memory."
    },
    {
      "anchor": "roof",
      "label": "Base case: fact(1) = 1",
      "prop": "lib:beacon_bell",
      "say": "On the roof we hit the base case, returning one so answers cascade down to twenty-four."
    }
  ],
  "tour": { "seconds": 30, "path": "ascend_then_descend" }
}
```

## Fields

Defined in `schema/scene-dsl-v0.schema.json` (`additionalProperties: false` at every object level):

| Field | Type | Rule |
|---|---|---|
| `dsl_version` | string | Fixed at `"0"`. Clients reject unknown major versions. |
| `template` | enum | One of the 8 [template IDs](../overview/templates.md). |
| `concept` | string | **1–80 characters.** Human-readable title shown on the map panel and video title card. |
| `stations` | array | **1–6** items, in route order (capped by manifest `max_stations`). |
| `stations[].anchor` | string | Slug (`^[a-z][a-z0-9_]*$`), defined by the template manifest. Unique per scene. |
| `stations[].label` | string | **1–40 characters.** Shown on gaze and in captions. |
| `stations[].say` | string | Non-empty, plain English, **≤ 25 words** (word cap and no-markdown rule enforced by the validator). |
| `stations[].prop` | string? | Optional. Matches `^(tripo|lib):[a-z0-9][a-z0-9_-]*$`. Props are decoration, never meaning. |
| `tour.seconds` | int | Strict integer fixed at `30` in v0. |
| `tour.path` | string | Slug defined in the template manifest's `tour_paths`. |

## Template manifest

Each template ships `templates/<id>/manifest.json` (validated against
`schema/template-manifest.schema.json`), so rules live in one place:

```json
{
  "id": "stack_tower",
  "title": "Stack Tower",
  "concept_family": "Recursion & the call stack",
  "metaphor": "Each recursive call adds a floor you climb; the base case sits on the roof, and return values travel back down.",
  "anchors": ["floor_1", "floor_2", "floor_3", "floor_4", "floor_5", "roof"],
  "required_anchors": ["roof"],
  "tour_paths": ["ascend_then_descend"],
  "max_stations": 6,
  "default_exemplar": "factorial_4.json",
  "status": "scaffold",
  "target_week": "W2"
}
```

Optional manifest keys: `suggested_props` (`{slug, description}` hints for planner grounding) and
`fallback_keywords` (terms used by deterministic offline routing).

## Response envelope (service → client)

Validated against `schema/response-envelope.schema.json`:

```json
{
  "scene": { "...": "the DSL document above" },
  "assets": {
    "tripo:brass_elevator": "primitive://brass_elevator",
    "lib:number_crate": "lib://number_crate",
    "audio:0": "audio://stub/3f8a1c9d0b2e4f6a1d2c3b4e.mp3"
  },
  "source": "generated | repaired | fallback",
  "trace_id": "…",
  "template_title": "Stack Tower",
  "validation_errors": [],
  "warnings": []
}
```

- `assets` keys match `tripo:<slug>`, `lib:<slug>`, or `audio:0`…`audio:5`.
- `source` tells the client and telemetry whether the scene passed first try, after 1 repair retry, or via curated fallback.
- `template_title`, `validation_errors`, and `warnings` are optional (omitted when empty in happy-path responses).

## Service HTTP endpoints

Exposed by `service/sia_service/api.py` (optional FastAPI extra):

| Method & path | Request | Response |
|---|---|---|
| `GET /health` | — | `{ status, dsl_version, templates, planner_mode }` |
| `GET /templates` | — | Summary list of all 8 loaded manifests |
| `POST /scenes` | `{ prompt, preferred_template?, source_type?: "text" \| "photo" \| "file" }` | Response envelope above |

## Open questions

- [ ] Where do the JSON Schema and template manifests live so both Python and Kotlin read the same files? (Proposal: `/schema` at repo root; draft scaffold currently splits JSON Schemas in `schema/` and manifests/exemplars in `templates/` — confirm in ADR-0002.)
- [ ] Per-station highlight state (e.g. which half of Halving Hall is dimmed): template-specific `params` object?
- [ ] Do we need per-station duration hints for the Tour Director, or derive from narration length?

**Previous:** [Architecture](index.md) · **Next:** [Planner & agentic RAG](planner.md)
