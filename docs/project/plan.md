# Build plan · 47 days

Each week ends with a build running in the emulator. Each week is a **GitHub milestone**; every
issue belongs to one.

| Week | Dates | Milestone | Deliverables |
|---|---|---|---|
| **W1** | Dec 16 – 22 | Foundation | PICO CLI setup + solar system smoke test in emulator · repo & license · video capture spike · **freeze DSL v0** |
| **W2** | Dec 23 – 29 | Scene compiler | DSL → SDK entities + SpatialUI panels · hand-author Stack Tower, Halving Hall, Room Network · station navigation |
| **W3** | Dec 30 – Jan 5 | Frontier generation | LLM planner with JSON-schema output · validator + 1 repair retry · Tripo pipeline with local cache + primitive fallbacks |
| **W4** | Jan 6 – 12 | Narration & interaction | TTS per station · caption panel · multi-window layout · gaze-to-inspect, pinch-to-advance · first-run onboarding |
| **W5** | Jan 13 – 19 | Tour export | Tour Director camera path · 9:16 encoder with captions + audio · share sheet · **scope freeze Jan 19** |
| **W6** | Jan 20 – 26 | Curate & polish | All 8 templates · curated showcase library · sound design · visual pass · reliability soak test |
| **W7** | Jan 27 – Feb 1 | Ship | Demo video · APK release · README + testing instructions · **submit on Devpost by Jan 31** |

## This week (W1 · as of Dec 21)

- [ ] Run the PICO setup prompt (picospaceprogram.com/setup/native-kotlin.md); confirm host support
- [ ] Pass the solar system smoke test in the PICO Emulator; keep the evidence folder
- [ ] One-day spike: can frames of the spatial scene be captured? Choose plan A or B (record with [Spike note template](../templates/spike-note.md))
- [ ] Freeze DSL v0 for CS & Algorithms (`schema/` + all 8 `templates/` + offline `service/` scaffold ready for review) and hand-author Stack Tower end to end
- [ ] Claim frontier-model and Tripo credits through app.picospaceprogram.com
- [ ] Choose and add a repo `LICENSE` file

!!! danger "After scope freeze (Jan 19)"
    Only `type:bug` issues and P0/P1 polish are accepted. Anything new gets label `P2` and waits for the roadmap.

**Previous:** [Project](index.md) · **Next:** [Risks & mitigations](risks.md)
