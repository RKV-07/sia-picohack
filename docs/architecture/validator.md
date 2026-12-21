# Validator & fallbacks

Stage 3. Guarantees the target **100 % of prompts end in a walkable scene**.

**Runs in:** `service/` · **Owner:** `area:validator` · **Code:** `service/sia_service/validator.py`, `orchestrator.py`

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

**Schema / structure** (aligned with `schema/scene-dsl-v0.schema.json`; full Draft 2020-12 check
also available via `validate_with_jsonschema()` when the optional `jsonschema` extra is installed):

- no unknown top-level, station, or tour fields (`additionalProperties: false`)
- `dsl_version == "0"`, known `template` ID, `concept` 1–80 chars, strict integer `tour.seconds == 30`
- response envelope checked via `validate_envelope()` before returning from the orchestrator

**Template rules** (from `templates/<id>/manifest.json`):

- 1 ≤ stations ≤ `max_stations` (≤ 6)
- every `anchor` exists in the template and is unique; all `required_anchors` present
- `tour.path` is listed in `manifest.tour_paths`
- `label` 1–40 chars, `prop` matches `^(tripo|lib):[a-z0-9][a-z0-9_-]*$`

**Content checks:** non-empty `say`, ≤ 25 words, no markdown code fences or list/heading markers
in `say`, non-ASCII English sanity warnings.

## Repair

Exactly **one** retry: send the original output plus the list of validation errors back to the LLM.
No loops: latency and cost stay bounded.

## Fallback

Pick the nearest curated scene: same template if routing succeeded, otherwise nearest by embedding
similarity between prompt and exemplar `concept`. Showcase scenes ship with cached assets and audio,
so fallback also works **offline**.

## Testing

Run offline with `pytest -v service/tests`:

- Golden tests (`service/tests/test_templates_golden.py`): every manifest & exemplar validates; schema enums match `templates/` directories.
- Mutation tests (`service/tests/test_validator_mutations.py`): 25 rule-violation cases each assert the expected error code.
- Orchestrator tests (`service/tests/test_orchestrator.py`): happy path, single repair retry, double-failure fallback, out-of-domain fallback.
- Soak test (W6): run a prompt set through the full pipeline; report generated / repaired / fallback rates.

**Previous:** [Planner & agentic RAG](planner.md) · **Next:** [Assets & voice](assets-voice.md)
