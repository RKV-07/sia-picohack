# Risks & mitigations

| Risk | Level | Mitigation | Owner |
|---|---|---|---|
| **Linux host:** the official setup guide covers macOS and Windows only. | :red_circle: High | Day 1: check current PICO host support. Fallback: Windows/macOS machine (dual boot or a teammate's). | |
| **Generation variance:** invalid or confusing scenes. | :red_circle: High | Constrained DSL, schema validator, 1 repair retry, fallback to nearest curated template. Domain scoped to CS & Algorithms. | |
| **Capture:** in-app capture of the spatial scene may not be exposed on the emulator. | :yellow_circle: Medium | W1 spike. Plan A: off-screen render → MediaCodec. Plan B: keyframe stills + captions + narration → 9:16 MP4. | |
| **Tripo** latency, quota or odd geometry. | :yellow_circle: Medium | Props are decoration. Pre-generated cached library; primitive placeholder first, hot-swap GLB. | |
| **TTS / LLM outage** during judging. | :yellow_circle: Medium | Showcase scenes ship with pre-rendered audio and cached assets; walkthrough works offline. | |
| **Spatial Mesh / Spatial ML** don't run on the emulator. | :green_circle: Low | Designed out: every input is text, a photo, or a file. | |
| **Scope creep** in 47 days. | :yellow_circle: Medium | Scope freeze Jan 19; final week is video, submission and fixes only. | |

Fill in **Owner** with a GitHub handle from [Team](../team/index.md). Each open risk should have a tracking issue.

**Previous:** [Build plan](plan.md) · **Next:** [Demo & submission](submission.md)
