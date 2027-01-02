# Planner & agentic RAG

Stages 1–2. Turns a prompt (text, photo of notes, or file) into a scene-DSL document.

## Responsibilities

1. **Normalize input.** Text as-is; photos and files → extracted text (LLM vision / document parsing).
2. **Route to a template.** Pick one of the 8 templates, or none (out of domain → fallback).
3. **Retrieve.** Pull grounding material from the concept knowledge base.
4. **Fill slots.** Produce DSL JSON using structured / JSON-schema-constrained output.
5. **Hand off** to the [validator](validator.md).

## Agentic RAG

The planner is a small agent loop rather than a single prompt, because correctness matters (judges
know CS) and the template choice changes what to retrieve.

```mermaid
flowchart TD
  Q[Prompt] --> R{Route:<br/>which template?}
  R -- out of domain --> FB[Nearest curated scene]
  R -- template T --> RET[Retrieve from KB<br/>filtered by T]
  RET --> ENOUGH{Enough to fill<br/>every station?}
  ENOUGH -- no, refine query --> RET
  ENOUGH -- yes --> GEN[Generate DSL<br/>schema-constrained]
  GEN --> VAL[[Validator]]
```

### Knowledge base (implemented)

`service/src/sia_service/rag/` holds the in-process index (no external vector store; deterministic
token overlap so the demo and tests run offline):

| Collection | Contents | Source |
|---|---|---|
| `concepts` | Curated notes per W2 template: definition, worked example, common misconception | `rag/data/concepts.json` |
| `exemplars` | The gold fixtures in `fixtures/` | read from disk, no copies |
| `props` | Cached `lib:` prop slugs and descriptions | `rag/data/props.json` |

Kept small and curated: retrieval quality beats corpus size in one domain.

### Tools exposed to the agent (implemented)

- `search_concepts(query, template, k)`: token-overlap search over `concepts`
- `get_exemplars(template, k)`: gold scenes for few-shot
- `list_props(template)`: cached props, so generation prefers zero-latency assets
- `get_template_manifest(template)`: anchors and limits, so the model knows the slots

## Open questions

- [x] Vector store: in-process index (no external store, offline-friendly) — implemented in `rag/`.
- [ ] Model choice and provider (claim credits via app.picospaceprogram.com). `HttpLLMProvider`
  defaults to an OpenAI-compatible `json_schema` endpoint (`PLANNER_MODEL`, default `gpt-4o-mini`).
- [ ] Budget: `max_steps=8` and `timeout=60 s` are the current caps before fallback (target total
  generate time 30–60 s). Tune after live evals.

## Implementation (service/src/sia_service/)

- `router.py`: LLM classification with a JSON schema (W2 templates + `out_of_domain`), keyword
  nearest-template fallback when the LLM is absent or fails.
- `planner.py`: one schema-constrained call; the user prompt carries the template manifest,
  retrieved concepts, one gold exemplar and cached props.
- `repair.py` retries once with the original scene, structured validation errors and the planner's
  template brief (allowed and required anchors, tour paths and the station limit). Its system prompt
  shares the planner's scene rules, because schema errors hide template errors from the error list.
- `orchestrator.py`: route -> plan -> validate -> (repair x1) -> fallback; `max_steps=8`,
  `timeout=60 s`; logs a `trace_id` and returns `source` = `generated` / `repaired` / `fallback`.
- `providers/`: `llm.py` (`LLMProvider` interface, `HttpLLMProvider`, `FakeLLM`), `tripo.py` and
  `tts.py` (cache first, see [Assets & voice](assets-voice.md)). No API keys are needed for tests or offline runs.
