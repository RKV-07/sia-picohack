# ADR-0002: Python generation service + thin Kotlin client

- **Status:** Proposed. Discuss in a Decision issue before W2.
- **Date:** 2026-12-20

## Context

Three of four team members work mainly in Python and AI orchestration (LLM pipelines, agentic RAG);
one is the frontend / Kotlin developer. The proposal does not specify where the planner, validator,
Tripo and TTS calls run. API keys must not ship inside the APK.

## Decision (proposed)

Stages 1–4 (planner, RAG, validator, assets, voice) run in a **Python service** behind one endpoint
(`POST /scenes`) returning the [response envelope](../architecture/scene-dsl.md#response-envelope-service-client).
The Kotlin app handles compile, render, interaction, tour and export, and caches scenes locally.

The JSON Schemas live in `schema/` and the template manifests/exemplars live in `templates/` at
the repo root, read by both `service/` and `client/`.

## Consequences

- Plays to the team's strengths; three people can work in parallel on the service.
- Keys stay server-side; credits are easy to meter.
- Needs hosting for the demo, plus the offline showcase path for judging if it's down.
- Network latency adds to the 30–60 s generate time.

## Alternatives considered

- **Everything on-device in Kotlin:** one codebase, but keys in the APK and the team's Python skills unused.
