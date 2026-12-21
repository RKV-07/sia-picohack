# Planner & agentic RAG

Stages 1–2. Turns a prompt (text, photo of notes, or file) into a scene-DSL document.

**Runs in:** `service/` · **Owner:** `area:planner`, `area:rag` · **Code:** `service/sia_service/planner.py`, `orchestrator.py`

!!! info "Current scaffold"
    `KnowledgeBase` and `PlannerLLM` protocols are defined alongside offline baselines
    (`RegistryKnowledgeBase` and `StubPlanner`), which route by `manifest.fallback_keywords` and
    return curated exemplars until a frontier LLM provider is wired in W3.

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

### Knowledge base (proposed)

| Collection | Contents | Used for |
|---|---|---|
| `concepts` | Curated, correct explanations per concept family (definitions, canonical worked examples like `fact(4)`, common misconceptions) | Factual grounding of `label` / `say` |
| `exemplars` | Hand-authored gold `scene.json` files per template | Few-shot examples; also the fallback pool |
| `props` | Prop library slugs + descriptions | Choosing `prop` values that are already cached |

Kept small and curated: retrieval quality beats corpus size in one domain.

### Tools exposed to the agent (proposed)

- `search_concepts(query, template)`: hybrid search over `concepts`
- `get_exemplars(template, k)`: gold scenes for few-shot
- `list_props(template)`: cached props, so generation prefers zero-latency assets
- `get_template_manifest(template)`: anchors and limits, so the model knows the slots

## Open questions

- [ ] Model choice and provider (claim credits via app.picospaceprogram.com).
- [ ] Vector store: in-process (e.g. a local index file) vs hosted. In-process keeps the demo offline-friendly.
- [ ] Budget: max agent steps / latency cap before we fall back (target total generate time 30–60 s).

**Previous:** [Scene DSL](scene-dsl.md) · **Next:** [Validator & fallbacks](validator.md)
