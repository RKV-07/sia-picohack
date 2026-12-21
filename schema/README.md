# Shared Schemas (`schema/`)

This directory is the **single source of truth** for the JSON contracts shared between the Python generation service (`service/`) and the PICO Spatial SDK Kotlin client (`client/`).

| File | Purpose |
|---|---|
| `scene-dsl-v0.schema.json` | Scene DSL v0 document (`scene.json`) produced by the planner and compiled by the client |
| `template-manifest.schema.json` | Schema for `templates/<id>/manifest.json` (anchors, required anchors, tour paths, station cap) |
| `response-envelope.schema.json` | `POST /scenes` response envelope combining `scene`, `assets`, `source`, and `trace_id` |

## Rules

- Per-template constraints (valid anchors, `required_anchors`, `tour_paths`, `max_stations`) live in `templates/<id>/manifest.json`, not duplicated inside these schemas.
- `schema/` is a **cross-cutting contract**: changes require a `type:decision` issue (or approved ADR), two-sided review (service + client), and matching updates to `docs/architecture/scene-dsl.md` in the same PR.
- Breaking changes bump the DSL major version (`dsl_version`) and add a new versioned schema file rather than silently mutating `v0`.

See `docs/architecture/scene-dsl.md`, `docs/decisions/0001-constrained-scene-dsl.md`, and `docs/team/index.md` for full context.
