---
hide: [navigation]
---

# Step Inside the Answer

**A spatial explainer generator for PICO OS 6.** Type an abstract concept, get a narrated 3D scene
you can walk through, and share it as a 30-second captioned tour video with one tap.

> *Walk through an idea until you understand it.*

<div class="grid cards" markdown>

-   :material-lightbulb-on-outline: **Overview**

    ---

    The problem, the idea, the user flow, and the CS & Algorithms launch domain.

    [:octicons-arrow-right-24: Read the overview](overview/index.md)

-   :material-sitemap-outline: **Architecture**

    ---

    The 8-stage pipeline: planner → validator → assets & voice → compiler → tour export.

    [:octicons-arrow-right-24: See the architecture](architecture/index.md)

-   :material-code-json: **Scene DSL**

    ---

    The contract between the generation service and the PICO client. Read this before touching either side.

    [:octicons-arrow-right-24: DSL reference](architecture/scene-dsl.md)

-   :material-account-group-outline: **Team workflow**

    ---

    How we collaborate through GitHub issues, labels, milestones and PRs.

    [:octicons-arrow-right-24: Working with issues](team/workflow.md)

</div>

## At a glance

| | |
|---|---|
| **Competition** | PICO Space Program · Build with AI 2026–27 · Track A (Android / Kotlin) |
| **Deadline** | Feb 1, 2027, 12:00 PM PT (we target **Jan 31**) |
| **Scope freeze** | Jan 19, 2027 |
| **Launch domain** | CS & Algorithms, 8 curated templates |
| **Output** | Walkable scene of ≤ 6 stations + 30 s, 9:16 captioned tour MP4 |
| **Frontier models** | LLM scene planning · Tripo 3D props · TTS narration |

## Quick start for contributors

```bash
git clone git@github.com:RKV-07/sia-picohack.git && cd sia-picohack
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve          # live preview at http://127.0.0.1:8000
```

Every push to `main` rebuilds and redeploys this site automatically.
