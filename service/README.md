# Generation Service (`service/`)

Python 3.11 implementation of **stages 1–4** of the Step Inside the Answer pipeline: prompt routing,
planner/RAG orchestration, schema + template validation (with one repair retry and offline fallback),
and asset/voice caching.

Core modules use **Python standard library only**, so unit, golden, mutation, and orchestrator tests
run offline with zero extra installs. HTTP serving and Draft 2020-12 `jsonschema` checks are optional
extras declared in `pyproject.toml`.

## Module map

| Module | Pipeline stage | Role |
|---|---|---|
| `sia_service/config.py` | — | Environment-backed `Settings` (no hardcoded secrets) |
| `sia_service/models.py` | Contract | Immutable dataclasses matching `schema/*.schema.json` |
| `sia_service/templates.py` | Registry | Loads `templates/*/manifest.json` + exemplars; nearest-exemplar fallback |
| `sia_service/validator.py` | Stage 3 | Structural, manifest, and content checks + optional `jsonschema` check |
| `sia_service/planner.py` | Stages 1–2 | `KnowledgeBase` / `PlannerLLM` protocols + deterministic `StubPlanner` |
| `sia_service/assets.py` | Stage 4 | Cached Tripo prop resolver with primitive fallback URIs |
| `sia_service/voice.py` | Stage 4 | Cached TTS synthesizer keyed by SHA-256(`voice`, normalized `say`) |
| `sia_service/orchestrator.py` | Stages 1–4 | Runs route → plan → validate → 1× repair → fallback → assets/voice |
| `sia_service/api.py` | Transport | Optional FastAPI wrapper: `GET /health`, `GET /templates`, `POST /scenes` |

## Commands

Run tests offline (from repo root):

```bash
pytest -v service/tests
```

Optional API + `jsonschema` install (inside a virtualenv):

```bash
cd service
pip install -e ".[api,schema,dev]"
uvicorn sia_service.api:create_app --factory --reload
```

See `docs/architecture/planner.md`, `docs/architecture/validator.md`, and `docs/architecture/assets-voice.md`.
