# Generation service (Python / FastAPI)

Stages 1–4 of the pipeline will live here. For Issue #1 the service only serves the curated
Stack Tower fixture, so the PICO app and the service share one contract.

- Reads `../schema/scene.schema.json`, `../schema/templates/*.manifest.json` and
  `../fixtures/*.json`. There is no second copy of the scene in Python.
- Paths are resolved from the package location, so it works from any working directory.
  Set `SIA_REPO_ROOT` to override.
- The fixture is validated (schema + template manifest) on every request; a broken fixture
  returns HTTP 500 `{"error": "scene_unavailable", ...}` instead of a broken scene.

## Requirements

Python **3.10+** (developed on 3.12). No API keys or paid services are used.

## Setup

```bash
cd service
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env               # optional; never commit .env
```

## Run

```bash
uvicorn sia_service.main:app --reload --port 8000
```

## Test

```bash
pytest
```

Covers: fixture validates against the schema and manifest, broken copies fail (schema and
template rules), `/health`, the response envelope, and four stations in order. Tests use no network.

## Try it

```bash
curl localhost:8000/health
# {"status":"ok"}

curl -X POST localhost:8000/scenes
curl -X POST localhost:8000/scenes -H 'content-type: application/json' -d '{"prompt":"explain recursion"}'
```

The body is optional and ignored until the planner exists. Response (envelope from
`docs/architecture/scene-dsl.md`):

```json
{
  "scene": { "dsl_version": "0", "template": "stack_tower", "concept": "Recursion: fact(4)",
             "stations": [ "... 4 stations ..." ], "tour": { "seconds": 30, "path": "ascend_then_descend" } },
  "assets": {},
  "source": "fallback",
  "trace_id": "866c7263c0544128873df5b4195af629"
}
```
