# Team

Four people. All four work on AI orchestration and Python; one is also the frontend (Kotlin / PICO)
developer. Ownership means *first reviewer and tie-breaker* for an area, not "only person who may touch it".

!!! todo "Fill in GitHub handles"
    Replace the placeholders below. Areas map 1:1 to `area:*` labels, so issues route automatically.

| Member | Primary areas (`area:*` labels) | Also reviews |
|---|---|---|
| `@member-1` (frontend) | `client`, `export` | `templates` |
| `@member-2` | `planner`, `rag` | `validator` |
| `@member-3` | `validator`, `templates`, schema / DSL | `planner`, `client` |
| `@member-4` | `assets`, `voice`, `infra` | `export`, `docs` |

**Docs** are everyone's job: a PR that changes an interface updates its page in the same PR.

## Cross-cutting contracts

These need a review from **both sides** before merging:

- `schema/` and [Scene DSL](../architecture/scene-dsl.md): service ↔ client
- Template manifests: templates ↔ validator ↔ compiler
- The `POST /scenes` response envelope: service ↔ client

**Previous:** [Demo & submission](../project/submission.md) · **Next:** [Getting started](getting-started.md) · [Working with issues](workflow.md)
