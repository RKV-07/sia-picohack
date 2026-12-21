# Architecture decisions

We record significant decisions as short **ADRs** (Architecture Decision Records), so anyone
(including judges reading the repo) can see *why* something is the way it is.

## Process

1. Open a **Decision (ADR)** issue from the issue templates. Discussion happens there.
2. Every team member reacts 👍 or comments with objections before the "decide by" date.
3. The author copies [the template](template.md) to `docs/decisions/NNNN-short-title.md`,
   adds it to `nav` in `mkdocs.yml`, and opens a PR that `Closes` the issue.

## Log

| ADR | Title | Status |
|---|---|---|
| [0001](0001-constrained-scene-dsl.md) | Constrained scene DSL instead of LLM-generated code | Accepted |
| [0002](0002-python-generation-service.md) | Python generation service + thin Kotlin client | Proposed |

**Previous:** [Tour Director & export](../architecture/tour-export.md) · **Next:** [Project](../project/index.md)
