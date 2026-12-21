# AGENTS.md — Step Inside the Answer

Canonical guide for AI coding/documentation agents and contributors working in `sia-picohack`.
Read this before editing code, schemas, templates, or docs.

## 1. Project snapshot & hard constraints

**Step Inside the Answer** is a spatial explainer generator for PICO OS 6 (PICO Space Program ·
Build with AI Competition 2026–27 · Track A: Android / Kotlin). Type a CS & Algorithms concept,
walk through a narrated 3D scene (≤ 6 stations), and export a 30-second, 9:16 captioned tour video.

Competition rules that **cannot be violated**:

- **PICO Emulator only.** No Spatial Mesh, no Spatial ML, no camera-driven features.
- **PICO Spatial SDK (Kotlin / Android) with `SpatialUI` inside `PicoTheme`.** Never use Material or Material3 components.
- **Runtime frontier models:** LLM scene planning, Tripo 3D props, TTS narration.
- **English only** for all code comments, UI copy, narration, docs, and submission materials.
- **Demo video ≤ 3:00**, real emulator capture only (no AI-generated footage standing in for the app).
- **No secrets committed.** API keys stay server-side in `service/` via environment variables (`.env` is gitignored); never embed keys in the Kotlin APK.

## 2. Repository map

| Path | Role |
|---|---|
| `schema/` | Single source of truth for JSON Schema Draft 2020-12 contracts (`scene-dsl-v0`, `template-manifest`, `response-envelope`) |
| `templates/<id>/` | All 8 CS & Algorithms templates: `manifest.json` + curated `exemplars/*.json` (few-shot + offline fallback pool) |
| `service/` | Python 3.11 generation service (stages 1–4): stdlib core, optional FastAPI & `jsonschema` extras, `tests/` |
| `client/` | Contract placeholder for the Native Kotlin / PICO Spatial SDK app (stages 5–8) |
| `docs/` | MkDocs Material site deployed to GitHub Pages on every push to `main` |
| `docs/templates/` | Reusable Markdown blueprints for crafting new docs pages |
| `mkdocs.yml` | Site configuration and authoritative `nav:` tree |
| `.github/` | Issue forms, PR template, and `docs.yml` CI (`mkdocs build --strict`) |
| `scripts/setup-github.sh` | One-time setup for GitHub labels and W1–W7 milestones |

## 3. Architecture & contract-first rules

The 8-stage pipeline splits cleanly at `scene.json` + asset URIs:

1. **Stages 1–4 (`service/`):** Prompt → Planner LLM (+ RAG) → Validator (schema + manifest rules, **exactly 1 repair retry**, curated fallback) → Assets & Voice (Tripo prop cache + primitive placeholders, TTS audio cache).
2. **Stages 5–8 (`client/`):** Deterministic Scene Compiler → Walkable scene (gaze, pinch, multi-window, diorama ↔ life size) → Tour Director (30 s cut) → 9:16 MP4 export & Android share sheet.

Non-negotiable invariants:

- **The LLM never writes free-form scene code.** It fills template slots defined in `schema/` and `templates/<id>/manifest.json`.
- **Single source of truth.** Never duplicate per-template anchors, `required_anchors`, `tour_paths`, or `max_stations` in Python/Kotlin/docs constants when they belong in `templates/<id>/manifest.json`.
- **100% walkable fallback.** Every prompt ends in a valid scene (`generated`, `repaired`, or `fallback`).
- **Props are decoration, never meaning.** Every scene must still teach the concept if every prop is a primitive placeholder.
- **Cross-cutting contracts** (`schema/`, `templates/*/manifest.json`, `POST /scenes` envelope) require two-sided review (service + client) and matching doc updates in the same PR.

## 4. Documentation crafting guide & outline

The docs site tells one continuous story from concept to execution. Every page should fit cleanly
into this reader journey:

```text
README.md → docs/index.md
  → Overview (why & what)
  → Architecture (how the 8 stages fit together)
  → Decisions (why key trade-offs were made)
  → Project (schedule, risks, submission)
  → Team (ownership, issue workflow, writing docs, doc templates)
```

### Section-by-section outline

| Section / page | Purpose & audience | Required contents | Keep out |
|---|---|---|---|
| `docs/index.md` | Hub for judges & new contributors | Pitch, 4 entry cards, at-a-glance facts table, quickstart | Deep specs or implementation logs |
| `docs/overview/concept.md` | Problem, method of loci, share loop | Concept-to-place table, share loop note, agentic symmetry | API schemas or sprint tasks |
| `docs/overview/experience.md` | 5-step user journey | Flow diagram, spatial capability table | SDK code details |
| `docs/overview/scope.md` | Launch domain & targets | 8 templates summary (links to catalog), reliability targets | Anchor-level details or unapproved post-comp scope |
| `docs/overview/templates.md` | Single catalog of all 8 templates | Exact IDs, anchors (**required**), tour paths, exemplars, week, status | Duplicated prose from `scope.md` |
| `docs/overview/constraints.md` | Non-negotiable competition rules | Checkable rules list | Preferences or style nits |
| `docs/architecture/index.md` | End-to-end 8-stage overview | Pipeline diagram, stage→owner table, system split, design principles | Field-level DSL rules |
| `docs/architecture/scene-dsl.md` | Contract reference (`v0`) | Canonical example, fields table, manifest snippet, response envelope, open questions | Planner prompt wording |
| `docs/architecture/planner.md` | Stages 1–2 design | Responsibilities, agentic RAG flow, KB collections, tools, open questions | Client rendering logic |
| `docs/architecture/validator.md` | Stage 3 safety net | Validation flowchart, checks, 1-shot repair rule, fallback strategy, test strategy | HTTP routing details |
| `docs/architecture/assets-voice.md` | Stage 4 caching & fallbacks | Tripo props policy, TTS cache key policy, offline showcase note, open questions | Tour MP4 encoding |
| `docs/architecture/compiler.md` | Stages 5–6 client responsibilities | Compile steps, `SpatialUI` panels, offline fixture workflow, open questions | Backend code |
| `docs/architecture/tour-export.md` | Stages 7–8 export | Tour budget, Plan A vs Plan B tabs, share intent | Unverified emulator claims |
| `docs/decisions/*.md` | Recorded ADRs | Context, Decision, Consequences, Alternatives (from `docs/decisions/template.md`) | Transient task notes |
| `docs/project/plan.md` | W1–W7 milestone plan | Weekly table, current-week checklist, scope freeze rule | Daily chat logs |
| `docs/project/risks.md` | Risk register | Risk, level, mitigation, owner handle | Closed resolved minutiae |
| `docs/project/submission.md` | Demo video, judging & Devpost checklist | ≤ 3:00 storyboard, 4 × 25% judging rubric, prize targets, submission checklist | Marketing fluff |
| `docs/team/index.md` | Area ownership & review rules | Member→`area:*` table, cross-cutting contracts | Personal bios |
| `docs/team/getting-started.md` | Local dev & agent onboarding | Offline `pytest`, docs preview, optional API smoke test, troubleshooting | Deep architecture specs |
| `docs/team/workflow.md` | Issue-driven collaboration | Issue→branch→PR→squash-merge flow, labels, agent PR note | MkDocs syntax |
| `docs/team/writing-docs.md` | Human docs guide | Preview/build commands, adding pages, syntax snippets, link hygiene | Full repo rules (link here) |
| `docs/templates/*.md` | Reusable authoring blueprints | Clean copy-pasteable page structures (see matrix below) | Completed feature docs |

### Which template to copy when crafting a new doc

| You are writing… | Copy from | Put it in |
|---|---|---|
| A new subsystem / pipeline page | `docs/templates/architecture-page.md` | `docs/architecture/<name>.md` |
| A dedicated guide for one of the 8 CS templates | `docs/templates/scene-template-doc.md` | `docs/architecture/` or new nav section |
| Research findings from a `type:spike` issue | `docs/templates/spike-note.md` | `docs/project/` or `docs/decisions/` (if it drives an ADR) |
| A step-by-step setup or contributor how-to | `docs/templates/feature-guide.md` | `docs/team/` or `docs/project/` |
| An architecture or contract decision (ADR) | `docs/decisions/template.md` | `docs/decisions/NNNN-short-title.md` |

### Writing & flow rules

1. **Document contracts and decisions, not code mechanics.** Explain *why* and *what crosses a boundary*; let source files explain line-by-line behavior.
2. **Keep every page easy to skim.** Lead with a 1–2 sentence summary, follow with a Mermaid diagram or compact table when it clarifies flow, and end unresolved design items under `## Open questions` using `- [ ]` checkboxes (each backed by an issue).
3. **Maintain reading flow.** Link back to prerequisite pages (e.g., `Scene DSL`, `Hard constraints`) and forward to the next stage or action so readers never hit a dead end.
4. **Update docs in lockstep with code.** Any PR that changes `schema/`, `templates/*/manifest.json`, an HTTP endpoint, or a user-facing flow must update the corresponding `docs/` page in the same PR.
5. **MkDocs Material conventions:**
   - Use admonitions (`!!! info`, `!!! warning`, `!!! tip`, `!!! danger`), `mermaid` fenced diagrams, `=== "Tab"` blocks, and `- [ ]` task lists (already enabled in `mkdocs.yml`).
   - Add **every** new page under `docs/` to `nav:` in `mkdocs.yml`. Orphan pages break the flow and fail checks.
   - Use **relative Markdown links** for pages inside `docs/` (for example `[Scene DSL](../architecture/scene-dsl.md)`).
   - **Do not** write relative Markdown links from inside `docs/` to files outside `docs/` (such as `../../schema/...` or `../../AGENTS.md`) — `mkdocs build --strict` rejects links outside `docs/`. Use inline code paths (`schema/scene-dsl-v0.schema.json`) or full GitHub URLs instead.
   - Prefer crisp, direct, concrete English. Avoid hype, filler intros, and unverified performance claims.

## 5. Development & issue workflow

Follow `docs/team/workflow.md`:

- **Every change starts as an issue** and lands via PR closing it (`Closes #N`).
- **Branch naming:** `<issue-number>-<short-name>` (never commit directly to `main`).
- **Commit messages:** imperative, referencing the issue (`Add validator repair test (#42)`).
- **PR descriptions:** note when code or docs were agent-generated (helps the Devpost "how it was built" write-up).
- **Python conventions (`service/`):** Python 3.11+, type annotations, immutable dataclasses for contract types, keep core `sia_service/` modules runnable on stdlib so offline tests work anywhere; guard optional deps (`fastapi`, `jsonschema`) cleanly.
- **Kotlin conventions (`client/`):** Native Kotlin, `SpatialUI` inside `PicoTheme`, no Material/Material3, load fixtures from `templates/` for backend-free dev.

## 6. Verification commands

Run what applies to your change before marking a PR ready:

```bash
# Offline Python suite: schemas, all 8 templates, validator mutations, orchestrator, docs link/nav graph
pytest -v service/tests

# Full MkDocs strict build (requires requirements-docs.txt in your virtualenv)
mkdocs build --strict

# Live docs preview
mkdocs serve
```

If optional dependencies are installed in your virtualenv (`pip install -e "service/[api,schema,dev]"`),
`service/tests/test_templates_golden.py` automatically runs Draft 2020-12 `jsonschema` validation too.

## 7. Guardrails (do / do not)

- **Do** keep `schema/`, `templates/`, `service/sia_service/`, and `docs/` consistent in the same PR.
- **Do** validate every exemplar and mutation case when touching DSL or validator rules.
- **Do** keep `CLAUDE.md` as a short pointer to this file (never fork instructions).
- **Do not** invent or stub PICO Spatial SDK APIs before the PICO CLI project is installed in `client/`.
- **Do not** add dependencies to `service/` core without updating `service/pyproject.toml` and `service/README.md`.
- **Do not** change `docs/decisions/0002-python-generation-service.md` status from `Proposed` to `Accepted` without team sign-off in a Decision issue.
- **Do not** commit `.env`, API keys, `.venv/`, `site/`, or generated build outputs.
