# Architecture

**The LLM never writes free-form code.** It fills the slots of a hand-built template using a small
scene DSL, which a deterministic compiler turns into PICO Spatial SDK entities.

## Pipeline

```mermaid
flowchart LR
  subgraph GEN["Generate · ~30–60 s first run, instant from cache"]
    P[1 · Prompt<br/>text, photo of notes, file] --> PL[2 · Planner LLM<br/>fills template slots<br/>as scene-DSL JSON]
    PL --> V[3 · Validator<br/>schema + template rules<br/>1 repair retry, fallback]
    V --> AV[4 · Assets & voice<br/>Tripo GLB props · TTS]
  end
  AV -- "scene.json + assets" --> C
  subgraph EXP["Experience & share"]
    C[5 · Scene compiler<br/>DSL → SDK entities<br/>+ SpatialUI panels] --> W[6 · Walkable scene<br/>stations, gaze, pinch,<br/>multi-window]
    W --> T[7 · Tour Director<br/>camera path, captions,<br/>30 s cut]
    T --> X[8 · Export & share<br/>9:16 MP4]
  end
```

| # | Stage | Page | Runs in |
|---|---|---|---|
| 1–2 | Prompt, Planner LLM (+ RAG) | [Planner & agentic RAG](planner.md) | Generation service |
| 3 | Validator | [Validator & fallbacks](validator.md) | Generation service (+ light re-check on client) |
| 4 | Assets & voice | [Assets & voice](assets-voice.md) | Generation service |
| 5–6 | Scene compiler, walkable scene | [Scene compiler](compiler.md) | Kotlin client |
| 7–8 | Tour Director, export | [Tour Director & export](tour-export.md) | Kotlin client |

The **contract** between the two halves is the [Scene DSL](scene-dsl.md): `scene.json` plus a set of
asset URLs. Either side can be developed against a fixture `scene.json` without the other running.

## System split (proposed)

!!! warning "Proposed: see [ADR-0002](../decisions/0002-python-generation-service.md)"
    The proposal doesn't say where stages 1–4 run. Our team is mostly Python / AI-orchestration,
    so the proposal is a **Python generation service** with a thin Kotlin client. Confirm it in the ADR issue.

```mermaid
flowchart LR
  subgraph Client["PICO app · Kotlin"]
    UI[SpatialUI panels] --> API[GenerationClient]
    API --> CACHE[(Local scene cache<br/>+ offline showcase)]
    CACHE --> COMP[Scene compiler]
    COMP --> TOUR[Tour Director / encoder]
  end
  subgraph Service["Generation service · Python"]
    EP[/POST /scenes/] --> ORCH[Orchestrator]
    ORCH --> RAG[(Concept KB<br/>+ template exemplars)]
    ORCH --> LLM[Planner LLM]
    ORCH --> VAL[Validator]
    ORCH --> TRIPO[Tripo client + prop cache]
    ORCH --> TTS[TTS client]
  end
  API -- HTTPS JSON --> EP
```

## Design principles

Reliable
:   Output is checked against a JSON schema and the template's rules (≤ 6 stations, labels ≤ 40 chars, narration ≤ 25 words).

Safe to fail
:   One repair retry, then the nearest curated scene. The user never sees a broken world.

Fast
:   Geometry already exists in templates; only text, props and voice are generated.

Directable
:   Every template defines its own camera path, which is what makes the 30-second export automatic.

## Repository modules

| Path | Covers |
|---|---|
| `schema/` | Shared Draft 2020-12 JSON Schemas (`scene-dsl-v0`, `template-manifest`, `response-envelope`) |
| `templates/` | All 8 CS & Algorithms `manifest.json` files and curated `exemplars/*.json` |
| `service/` | Python 3.11 generation service (stages 1–4); stdlib core + optional FastAPI / `jsonschema` |
| `client/` | Contract placeholder awaiting the PICO CLI Native Kotlin project (stages 5–8) |

**Previous:** [Hard constraints](../overview/constraints.md) · **Next:** [Scene DSL](scene-dsl.md)
