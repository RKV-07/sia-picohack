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

## Structured errors

`service/src/sia_service/validator.py` returns a list of `ValidationError(code, path, message)`
instead of plain strings, so the repair step can feed precise errors back to the LLM and tests can
assert the exact rule that fired.

| Code | Rule |
|---|---|
| `missing_field` | required field absent (path points at the field) |
| `unknown_field` | `additionalProperties` violated |
| `invalid_type`, `invalid_enum`, `invalid_const` | schema type / enum / constant |
| `no_stations`, `too_many_stations` | station count outside 1–6 (or `max_stations`) |
| `label_too_long`, `say_too_many_words`, `empty_text` | length / blank text limits |
| `markdown_in_say` | backticks or markdown in `say` |
| `invalid_prop`, `invalid_anchor`, `invalid_tour_path` | pattern violations, or a `prop` ending in a newline |
| `wrong_template`, `unknown_anchor`, `duplicate_anchor`, `missing_required_anchor`, `unknown_tour_path` | template-manifest rules |
| `non_english_text` | text contains non-Latin letters |
| `invalid_text` | text contains a broken character, such as half an emoji |

`service/src/sia_service/validation.py` keeps the string-returning `validate_scene()` facade used by
existing callers and tests.

## Repair

Exactly **one** retry: send the original output plus the list of validation errors back to the LLM.
No loops: latency and cost stay bounded.

## Fallback

Pick the nearest curated scene: same template if routing succeeded, otherwise nearest by embedding
similarity between prompt and exemplar `concept`. Showcase scenes ship with cached assets and audio,
so fallback also works **offline**.

Implemented in `service/src/sia_service/fallback.py`:

- `pick_fallback(template_id, prompt)` tries the routed template's fixture, then the fixture whose
  concept / name / metaphor is closest to the prompt, then the default showcase fixture. Broken or
  missing fixtures are skipped, so it raises `FixtureError` only if no curated scene is readable.
- `similarity(prompt, scene, manifest)` is deterministic token overlap today (no dependencies);
  swap its body for embeddings later without changing callers.
- `nearest_template(prompt)` returns the closest template id, or `stack_tower` on ties / empty input.

## Testing

- Golden tests: every exemplar must validate.
- Mutation tests: break each rule and assert the right error.
- Soak test: `service/evals/prompts.txt` has 36 prompts (10 per W2 template + 6 out-of-domain).
  `python evals/run.py --mode fake` runs offline; `PLANNER_API_KEY=... python evals/run.py` reports
  the live generated / repaired / fallback rates, walkable rate and p50/p95 latency.
