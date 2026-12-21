# Step Inside the Answer

Spatial explainer generator for PICO OS 6. Type an abstract concept, walk through a narrated 3D
scene, and share it as a 30-second captioned tour video.

PICO Space Program · Build with AI Competition 2026–27 · Track A (Android / Kotlin)

- **Docs:** https://rkv-07.github.io/sia-picohack/
- **Proposal:** [Step-Inside-the-Answer_Proposal.pdf](Step-Inside-the-Answer_Proposal.pdf)
- **Agent & docs guide:** [AGENTS.md](AGENTS.md) ([CLAUDE.md](CLAUDE.md) points here)
- **How we work:** every change starts as an issue. See [Working with issues](docs/team/workflow.md).

## Repository layout

| Path | Purpose |
|---|---|
| `schema/` | Shared JSON Schema Draft 2020-12 contracts (DSL v0, template manifest, response envelope) |
| `templates/` | All 8 CS & Algorithms template manifests and curated exemplar scenes |
| `service/` | Python 3.11 generation service (stages 1–4); stdlib core + optional FastAPI / `jsonschema` |
| `client/` | Contract placeholder for the Native Kotlin / PICO Spatial SDK app (stages 5–8) |
| `docs/` | MkDocs Material documentation site (includes `docs/templates/` authoring blueprints) |
| `AGENTS.md` | Canonical rules, repo map, and documentation crafting outline for agents and contributors |

## Quick checks locally

```bash
# Offline tests (schemas, 8 templates, validator mutations, orchestrator, docs nav/links)
pytest -v service/tests

# Docs preview
pip install -r requirements-docs.txt
mkdocs serve
```
