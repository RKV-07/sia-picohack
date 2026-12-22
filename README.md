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
  templates/stack_tower.manifest.json  anchors, required anchors, tour paths, max stations, layout
fixtures/
  stack_tower.recursion_fact4.json   gold scene: the single source of truth for Python and Kotlin
service/                             Python FastAPI service: see service/README.md
app/                                 Kotlin PICO app (Spatial SDK 6.3.4 + SpatialUI): see app/README.md (written, not yet built/run)
docs/                                documentation site (MkDocs)
```

## Run the service (Issue #1)

```bash
cd service && python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]" && pytest
uvicorn sia_service.main:app --port 8000
curl -X POST localhost:8000/scenes     # envelope with source "fallback"
```

`POST /scenes` loads `fixtures/stack_tower.recursion_fact4.json` (validated against the schema and
manifest) and wraps it in the response envelope. The app bundles the same fixture as an asset, so it
runs without the backend. It renders the tower and steps through the stations with a caption panel (label + `say`).
See [app/README.md](app/README.md) for what was verified and [app/PICO_SDK_NOTES.md](app/PICO_SDK_NOTES.md) for SDK facts.
