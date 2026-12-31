# Step Inside the Answer

Spatial explainer generator for PICO OS 6. Type an abstract concept, walk through a narrated 3D
scene, and share it as a 30-second captioned tour video.

PICO Space Program · Build with AI Competition 2026–27 · Track A (Android / Kotlin)

- **Docs:** https://rkv-07.github.io/sia-picohack/
- **Proposal:** [Step-Inside-the-Answer_Proposal.pdf](Step-Inside-the-Answer_Proposal.pdf)
- **How we work:** every change starts as an issue. See [Working with issues](docs/team/workflow.md).

## Docs locally

```bash
pip install -r requirements-docs.txt
mkdocs serve
```

## Repository layout

```
schema/
  scene.schema.json                  DSL v0 as JSON Schema (shared by both sides)
  templates/<id>.manifest.json       anchors, required anchors, tour paths, max stations, layout
fixtures/<id>.<name>.json            gold scenes: the single source of truth for Python and Kotlin
service/                             Python FastAPI service: see service/README.md
app/                                 Kotlin PICO app (Spatial SDK 6.3.4 + SpatialUI): see app/README.md (builds in CI, not yet run in the emulator)
docs/                                documentation site (MkDocs)
```

W2 templates with a manifest and a gold fixture: `stack_tower` (recursion), `halving_hall`
(binary search) and `room_network` (graph search). The other five land in W6.

## Run the service

```bash
cd service && python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]" && pytest
uvicorn sia_service.main:app --port 8000
curl -X POST localhost:8000/scenes -H 'content-type: application/json' -d '{"prompt":"How does recursion work?"}'
```

`POST /scenes` runs the planner pipeline: router → RAG → schema-constrained LLM → validator (one
repair retry) → fallback, and always returns a valid scene. `source` tells you how it was made
(`generated`, `repaired` or `fallback`). Without `PLANNER_API_KEY` the service stays offline and
returns the curated fallback. Evals live in `service/evals/prompts.txt`; see
[service/README.md](service/README.md).

The app bundles the same fixtures as assets, so it runs without the backend. It renders the tower
and steps through the stations with a caption panel (label + `say`).
See [app/README.md](app/README.md) for what was verified and [app/PICO_SDK_NOTES.md](app/PICO_SDK_NOTES.md) for SDK facts.
