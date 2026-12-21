# Getting started

Clone the repo and run offline checks, docs preview, or the optional HTTP service in a few minutes.

## Prerequisites

- **Python 3.11+** and `git`
- **GitHub CLI (`gh`)** if picking up issues via [Working with issues](workflow.md)
- Keep [Hard constraints](../overview/constraints.md) in mind — never commit `.env` or API keys

## 1. Clone and run offline tests

Core `service/` modules use the Python standard library only, so tests run with no extra installs
or API keys:

```bash
git clone git@github.com:RKV-07/sia-picohack.git && cd sia-picohack
pytest -v service/tests
```

Expected: golden checks across `schema/` and all 8 `templates/`, validator mutation tests,
orchestrator repair/fallback tests, and docs nav/link checks pass (the optional `jsonschema` test
skips if `jsonschema` is not installed).

## 2. Preview and verify docs

Use a virtual environment so `mkdocs-material` matches CI:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve            # live preview at http://127.0.0.1:8000
mkdocs build --strict   # same check .github/workflows/docs.yml runs
```

## 3. Run the optional HTTP service & Draft 2020-12 checks

```bash
pip install -e "service/[api,schema,dev]"
pytest -v service/tests                               # now executes jsonschema checks too
uvicorn sia_service.api:create_app --factory --reload # http://127.0.0.1:8000
```

Smoke-test the running service:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/templates
curl -X POST http://127.0.0.1:8000/scenes \
  -H "Content-Type: application/json" \
  -d '{"prompt": "How does recursion work?"}'
```

The default `SIA_PLANNER_MODE=stub` routes by keyword and returns curated exemplars offline with
`primitive://` and `audio://stub/` placeholder URIs. See `service/.env.example` for future provider
variables.

## 4. PICO Kotlin client

`client/` is currently a contract placeholder (see `client/README.md`). Drop the PICO CLI Native
Kotlin project (`picospaceprogram.com/setup/native-kotlin.md`) into `client/` once the emulator
solar-system smoke test passes (W1).

## 5. Working with AI agents

Point Claude Code or any other coding/docs agent at `AGENTS.md` (and `CLAUDE.md`, which delegates
to it) plus the issue: `gh issue view <N>`. It contains the repo map, hard constraints, doc outline,
and verification commands.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `test_optional_jsonschema_draft_2020_12_validation` skipped | `jsonschema` extra not installed | Run `pip install -e "service/[schema]"` inside your venv |
| `mkdocs` cannot load `material` theme | Using system `mkdocs` instead of venv | Activate `.venv` and run `pip install -r requirements-docs.txt` |
| `mkdocs build --strict` fails on a link | Relative Markdown link escapes `docs/` | Replace with inline code path (`schema/...`) or a GitHub URL |
| No PICO Spatial SDK locally | Linux host or CLI setup not yet run | See [Risks & mitigations](../project/risks.md) and `client/README.md` |

**Previous:** [Team](index.md) · **Next:** [Working with issues](workflow.md)
