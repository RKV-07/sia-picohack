# Scene Templates (`templates/`)

Hand-authored metadata and curated exemplar scenes for all **8 CS & Algorithms launch templates** (see `docs/overview/scope.md`).

## Layout

```text
templates/
├── README.md
└── <template_id>/
    ├── manifest.json            # Single source of truth for anchors, tour paths, station cap
    └── exemplars/
        └── <slug>.json          # Valid Scene DSL v0 fixture (few-shot + offline fallback)
```

## Launch inventory

| Template ID | Title | Concept family | Target week | Status |
|---|---|---|---|---|
| `stack_tower` | Stack Tower | Recursion & the call stack | W2 | `scaffold` |
| `halving_hall` | Halving Hall | Binary search | W2 | `scaffold` |
| `room_network` | Room Network | Graph search (BFS / DFS) | W2 | `scaffold` |
| `split_merge_plaza` | Split & Merge Plaza | Merge sort | W6 | `scaffold` |
| `locker_wall` | Locker Wall | Hash tables | W6 | `scaffold` |
| `stepping_stones` | Stepping Stones | Linked lists & pointers | W6 | `scaffold` |
| `branching_garden` | Branching Garden | Binary search trees | W6 | `scaffold` |
| `growth_valley` | Growth Valley | Big-O growth | W6 | `scaffold` |

## Lifecycle states

- `scaffold` — Manifest and exemplar exist and pass schema/validator tests; client 3D geometry not yet authored.
- `authored` — Hand-authored 3D geometry and camera path run in the PICO Emulator with matching anchor IDs.
- `polished` — Visual pass, cached props, pre-rendered narration, and soak test complete.

## Rules

- Every `manifest.json` must validate against `schema/template-manifest.schema.json`.
- Every `exemplars/*.json` must validate against `schema/scene-dsl-v0.schema.json` and its own `manifest.json`.
- Changes to anchors, `required_anchors`, or `tour_paths` are **cross-cutting contract changes** (review from templates + validator + client).
- Never encode meaning exclusively in a `prop`: every scene must remain understandable when every prop is replaced by a primitive placeholder.
