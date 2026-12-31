# Generation service (Python / FastAPI)

Stages 1–4 of the pipeline live here. `POST /scenes` runs the planner agent loop (router → RAG →
schema-constrained LLM → validator → one repair retry → fallback) and always returns a valid scene.
Without `PLANNER_API_KEY` it serves the curated fallback, so the PICO app and the service still
share one contract offline.

- Reads `../schema/scene.schema.json`, `../schema/templates/*.manifest.json` and
  `../fixtures/*.json`. There is no second copy of the scene in Python.
- Paths are resolved from the package location, so it works from any working directory.
  Set `SIA_REPO_ROOT` to override.
- The fixture is validated (schema + template manifest) on every request. A broken fixture is
  skipped; only when no curated scene is left does it return HTTP 500
  `{"error": "scene_unavailable", ...}`.

## Templates

W2 ships three templates, each with a manifest (`schema/templates/<id>.manifest.json`) and a gold
fixture (`fixtures/<id>.<name>.json`):

| Template id | Fixture |
|---|---|
| `stack_tower` | `stack_tower.recursion_fact4.json` |
| `halving_hall` | `halving_hall.binary_search_23.json` |
| `room_network` | `room_network.bfs_rooms.json` |

`paths.FIXTURES_BY_TEMPLATE` maps a template id to its fixture, and
`scenes.template_fallback_scene(template_id)` returns that template's validated fixture (unknown ids
fall back to the default).

`fallback.pick_fallback(template_id, prompt)` is the Stage 3 safety net: it returns a validated
curated scene, preferring the routed template's fixture, then the nearest fixture to the prompt,
then the default showcase, then any other curated scene. `fallback.similarity()` is deterministic token overlap today and can be
swapped for embeddings later.

## Pipeline (Issue #4)

`POST /scenes` now runs the full agent loop (`orchestrator.generate_scene`):

```
prompt -> router -> planner (+ RAG) -> validator -> (repair x1) -> fallback
```

| Module | Role |
|---|---|
| `router.py` | prompt -> `stack_tower` / `halving_hall` / `room_network` / `out_of_domain` (LLM, keyword fallback) |
| `planner.py` | one JSON-schema-constrained LLM call grounded in the KB |
| `repair.py` | exactly one retry with structured validation errors |
| `orchestrator.py` | step + latency budget, `trace_id`, final `source` |
| `fallback.py` | nearest curated scene, always valid |
| `providers/` | `llm.py` (HTTP + fake), `tripo.py` / `tts.py` (cached + remote + null) |
| `assets.py` | fills the envelope `assets` map from Tripo/TTS providers (`tripo:<slug>`, `audio:<i>`) |
| `cache.py` | disk cache for prop GLBs and narration MP3s; `/assets/<file>` serves it offline |

Pre-populate the offline showcase cache (with keys) and that is all the demo needs:

```bash
TRIPO_API_KEY=... TTS_API_KEY=... python scripts/build_showcase.py
```

Real providers are cache-first, but `POST /scenes` only serves assets already in the cache
(`from_cache()`); it never calls Tripo/TTS, so a slow voice or prop service cannot delay a request.
Run `scripts/build_showcase.py` with keys to generate missing props/audio once and fill the cache;
`GET /assets/<file>` then serves cached files offline with no key. Asset resolution is also bounded
by the orchestrator's time budget and counted in `latency_ms`.

`source` in the envelope is `generated`, `repaired` or `fallback`. With no `PLANNER_API_KEY` (or
no LLM injected) the service returns the curated fallback — fully offline.

## Evals

`evals/prompts.txt` holds 36 prompts (10 per W2 template + 6 out-of-domain). Run the harness from
`service/`:

```bash
python evals/run.py --mode fake            # offline: gold fake LLM, proves 100% walkable
python evals/run.py --mode fake --markdown # paste-ready Markdown table
PLANNER_API_KEY=... python evals/run.py    # live: real generated / repaired / fallback rates
PLANNER_API_KEY=... python evals/run.py --markdown   # paste into the issue comment
python evals/run.py --mode live --json out.json   # full per-prompt rows
```

The report prints the generated / repaired / fallback rates, walkable rate, p50/p95 latency and a
per-template breakdown. `--mode fake` needs no network or API key.

Put `PLANNER_API_KEY`, `PLANNER_BASE_URL` and `PLANNER_MODEL` in `service/.env` (see
`.env.example`); the provider loads `service/.env` and `./.env` automatically. The request uses
strict JSON-schema mode with a stripped schema (`provider_schema`: `$ref` inlined, validation
keywords dropped, optional fields nullable) and strips `null`s from the reply before the validator
runs. HTTP errors keep the status code and response body in `LLMError`.

## Knowledge base & agent tools

`rag/` is an in-process knowledge base (no external vector store):

| Collection | File | Tools |
|---|---|---|
| `concepts` | `rag/data/concepts.json` | `search_concepts(query, template, k)` |
| `exemplars` | `fixtures/` (read from disk) | `get_exemplars(template, k)` |
| `props` | `rag/data/props.json` | `list_props(template)` |
| manifests | `schema/templates/` | `get_template_manifest(template)` |

## Requirements

Python **3.10+** (developed on 3.12). No API keys or paid services are needed for tests, offline
runs or `--mode fake` evals; a live planner needs `PLANNER_API_KEY` (see `.env.example`).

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

Covers: schema and manifest validation for all three W2 templates, structured validator error codes
and one mutation per rule, fallback selection, the RAG knowledge base, router/planner/repair, every
orchestrator path (generated, repaired, fallback, budget), `/health`, the response envelope, the eval
harness and the API with a fake LLM. Tests use no network and no API keys.

## Try it

```bash
curl localhost:8000/health
# {"status":"ok"}

curl -X POST localhost:8000/scenes
curl -X POST localhost:8000/scenes -H 'content-type: application/json' -d '{"prompt":"explain recursion"}'
```

The body is optional: an empty or missing prompt goes straight to the curated fallback. With an LLM
configured, `source` is `generated`, `repaired` or `fallback`. Response (envelope from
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
