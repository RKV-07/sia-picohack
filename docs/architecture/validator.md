# Validator & fallbacks

Stage 3. Guarantees the target **100 % of prompts end in a walkable scene**.

```mermaid
flowchart LR
  IN[Planner output] --> S{JSON schema OK?}
  S -- no --> REP
  S -- yes --> T{Template rules OK?}
  T -- no --> REP[Repair retry ×1<br/>errors fed back to LLM]
  T -- yes --> OUT[source: generated]
  REP --> S2{Valid now?}
  S2 -- yes --> OUT2[source: repaired]
  S2 -- no --> FB[Nearest curated scene<br/>source: fallback]
```

## Checks

**Schema:** types, required fields, enums (`template`, `tour.path`).

**Template rules** (from the template manifest):

- 1 ≤ stations ≤ `max_stations` (≤ 6)
- every `anchor` exists in the template and is unique; `required_anchors` present
- `label` ≤ 40 chars, `say` ≤ 25 words
- `prop` refers to a known prefix (`tripo:` / `lib:`)

**Content checks (proposed, cheap):** no empty strings, no code fences or markdown in `say`,
English only.

## Repair

Exactly **one** retry: send the original output plus the list of validation errors back to the LLM.
No loops: latency and cost stay bounded.

## Fallback

Pick the nearest curated scene: same template if routing succeeded, otherwise nearest by embedding
similarity between prompt and exemplar `concept`. Showcase scenes ship with cached assets and audio,
so fallback also works **offline**.

## Testing

- Golden tests: every exemplar must validate.
- Mutation tests: break each rule and assert the right error.
- Soak test (W6): run a prompt set through the full pipeline; report the generated / repaired / fallback rates.
