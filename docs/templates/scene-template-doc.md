# `<Template Title>` (`<template_id>`)

One-sentence description of the CS & Algorithms concept family and the spatial metaphor that teaches it.

| Field | Value |
|---|---|
| **Template ID** | `` `<template_id>` `` |
| **Concept family** | `<e.g. Recursion & the call stack>` |
| **Manifest** | `` `templates/<template_id>/manifest.json` `` |
| **Default exemplar** | `` `templates/<template_id>/exemplars/<slug>.json` `` |
| **Target week** | `W2` / `W6` |
| **Status** | `scaffold` / `authored` / `polished` |

## Spatial metaphor

Explain how walking this route makes the concept's structure visible (what contains what, what
happens first, how state changes at each stop).

## Anchors & route

Mirror `templates/<template_id>/manifest.json` without inventing extra anchors:

| Anchor | Required? | Role in the explanation |
|---|---|---|
| `<anchor_1>` | Yes / No | `<what happens here>` |

**Tour paths:** `` `<path_id>` `` — `<one-line camera motion summary for the 30 s cut>`.

## Worked exemplar

Summarize the canonical concept in the default exemplar (for example `fact(4)`). Keep `label`
≤ 40 characters and `say` ≤ 25 words.

## Prop palette (decorative only)

| Prop slug | Role | Fallback primitive |
|---|---|---|
| `lib:<slug>` or `tripo:<slug>` | `<visual flair>` | `<cube / cylinder / sign>` |

!!! tip "Props are decoration, never meaning"
    Confirm the scene still teaches the concept if every prop renders as a placeholder primitive.

## Validation & edge cases

- Common mistakes the planner makes on this concept family.
- Required anchors or ordering rules to watch during soak testing.

## Offline readiness checklist

- [ ] `manifest.json` passes `schema/template-manifest.schema.json`
- [ ] Default exemplar passes `service/tests/test_templates_golden.py`
- [ ] Client 3D geometry matches every manifest anchor ID
- [ ] Pre-rendered showcase audio and cached props bundled
