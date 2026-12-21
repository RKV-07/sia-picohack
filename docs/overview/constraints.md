# Hard constraints

These come from the competition rules and repo security policy. A PR that violates one is not
mergeable.

| Rule | What it forbids | How it's checked |
|---|---|---|
| **PICO Emulator only** | Spatial Mesh, Spatial ML, camera-driven features | PR review + emulator run |
| **`SpatialUI` inside `PicoTheme`** | Material or Material3 components in `client/` | PR review |
| **Runtime frontier models** | Static-only demo pretending to generate scenes | LLM planner + Tripo props + TTS narration at runtime |
| **No secrets in git or APK** | Committed `.env`, hardcoded API keys, keys bundled in Kotlin | `.gitignore` + PR review (keys stay in `service/`) |
| **English only** | Non-English code comments, UI copy, narration, or docs | Validator ASCII warning + PR review |
| **Demo video ≤ 3:00, real capture** | AI-generated footage standing in for the app | Final YouTube video check before Jan 31 |
| **Frontier Models disclosure** | Omitting which AI tools/models were used and how | Devpost write-up + PR agent-usage notes |

**Previous:** [Template catalog](templates.md) · **Next:** [Architecture](../architecture/index.md)
