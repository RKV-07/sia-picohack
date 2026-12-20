# ADR-0001: Constrained scene DSL instead of LLM-generated code

- **Status:** Accepted (from the project proposal)
- **Date:** 2026-12-16

## Context

LLM output varies. A scene that fails to load, or teaches something wrong, during judging is fatal.
We have 47 days and need 100 % of prompts to end in a walkable scene.

## Decision

The LLM fills slots in hand-built templates using a small JSON [scene DSL](../architecture/scene-dsl.md).
A deterministic compiler turns the DSL into Spatial SDK entities. Output is schema- and rule-validated,
with one repair retry and a curated fallback.

## Consequences

- Reliability and speed: geometry is pre-built; only text, props and voice are generated.
- Every template has a known camera path → the 30 s export is automatic.
- Expressiveness is limited to 8 templates; new concept families need new templates.
- The DSL becomes a cross-team contract and needs versioning.

## Alternatives considered

- **LLM generates Kotlin / scene code at run time:** unverifiable, slow, unsafe to execute.
- **Fully free-form scene graph:** too much variance to curate in one domain within the timeline.
