# Demo & submission

## Fit with judging criteria

Every submission is scored equally across four criteria (from the project proposal):

| Criterion | Weight | Where Step Inside the Answer earns it |
|---|---|---|
| **Innovation & Creativity** | 25% | Explanations you can stand inside: multi-window layout, gaze/pinch input, passthrough anchoring, and tabletop-to-life-size scaling. |
| **Spatial Experience Design** | 25% | Prompt chips + three sample concepts for onboarding; fixed station route with a clear "next"; floating route-map panel; consistent panel placement. |
| **Technical Implementation** | 25% | Runs in the PICO Emulator with zero camera/ML dependency; constrained DSL v0 + validator + fallbacks; `SpatialUI` inside `PicoTheme` (no Material); built with Claude Code and the PICO CLI. |
| **Polish & Presentation** | 25% | Cohesive visual language across all 8 templates, narration and sound cues, and real emulator capture ending on the exported tour. |

## Demo video storyboard (≤ 3:00)

| Time | Beat | On screen |
|---|---|---|
| 0:00–0:15 | Hook | Exported 9:16 tour plays: "This is recursion. You just walked through it." |
| 0:15–0:40 | Ask | Typing "How does recursion work?"; progress panel shows plan → props → voice. |
| 0:40–1:30 | Step inside | Tabletop diorama in the room, then life size. Stations, gaze labels, pinch, route map. |
| 1:30–2:05 | Export & share | One tap; 30 s video renders and plays; Android share sheet opens. |
| 2:05–2:40 | Under the hood | DSL, validator, compiler; Tripo and TTS; Claude Code + PICO CLI building the app. |
| 2:40–3:00 | Close | Montage of Halving Hall and Locker Wall, then title card. |

All footage is real emulator capture.

## Prize targets

| Prize | Top award | Why we qualify |
|---|---|---|
| Best Android Track Submission | $10,000 | Native Kotlin, PICO Spatial SDK, SpatialUI (Compose) |
| Best Use of Frontier Models | $1,500 | LLM plans each scene, Tripo generates props, TTS narrates, all at run time |
| Best Student / Lab / Uni / Club Project | $1,000 | All-student team |

An entrant can win at most two prizes, and at most one per track or category. The University Cup
counts toward that limit, so the realistic best outcome is a Track A placing plus one bonus award.

## Submission checklist

- [ ] GitHub repo public, **or** private with `@picospaceprogram-judge` as read-only collaborator
- [ ] License shown in the repo's About section
- [ ] Installable APK as a GitHub release or download link
- [ ] Testing instructions for the PICO Emulator
- [ ] Demo video ≤ 3 min, public on YouTube
- [ ] Devpost text: inspiration, how it was built, AI tools and models, track and categories, future plans
- [ ] Every member names their university or club at registration
- [ ] All materials in English
- [ ] Submitted before **Feb 1, 2027, 12:00 PM PT** (target Jan 31)
