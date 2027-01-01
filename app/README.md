# PICO app (Kotlin)

Client for stages 5–8 of the pipeline. Gradle multi-project:

| Module | What | Status |
|---|---|---|
| `:core` | Plain-JVM logic: DSL models, strict parser + validation, `StationNavigator`, `SceneLayout`, `SceneFit`, `SceneBundle` | Unit tests pass in CI |
| `:pico` | The PICO app: Spatial SDK + SpatialUI in `PicoTheme`, generic primitive scene, scene picker, caption panel, Next/Back/Restart buttons | **Runs in the PICO Emulator** with all three bundled scenes (2027-01-01) |

Spatial SDK **6.3.4**, Gradle 8.13, AGP 8.13.2, Kotlin 2.1.20, JDK 21: all taken from real PICO sample projects.
See **[PICO_SDK_NOTES.md](PICO_SDK_NOTES.md)** for versions, sources, emulator/Linux findings and the
evidence for every SDK call.

## How it works

1. `:pico` copies the fixtures and manifests into the app's assets at build time
   (`syncSceneAssets` in `pico/build.gradle.kts`). There is one committed copy of each file; the
   same files are what the Python service returns.
2. `TourScreen` starts on a **prompt panel**: pick an example prompt (or "Open offline showcase"
   to pick one of the three bundled scenes with no backend). A prompt calls `HttpGenerationClient`
   (`:core`) → `POST /scenes` on `http://10.0.2.2:8000` (the host machine from the emulator) and
   validates the envelope against the template manifest. Relative asset URLs (`/assets/<file>`) are
   resolved against that service base URL, so links work without `SIA_PUBLIC_BASE_URL` on the server.
3. `SceneLayout` maps each manifest anchor to a box, `SceneFit` centres and scales it, and
   `CompiledScene` draws one primitive cylinder per anchor (current = amber, visited = blue,
   upcoming = grey or red for a roof, anchors no station uses = dark). No code branches on a template id.
4. `CaptionPanel` shows the current station's `label` and `say`; **Next station / Back / Restart /
   New prompt** (SpatialUI `Button`s, pressable by controller ray or hand pinch) call `TourState`,
   which wraps `StationNavigator`.

!!! note "Typed prompt input"
    The 6.3.4 SpatialUI samples available here show buttons and text but no text-input component, so
    the prompt panel uses example-prompt buttons. Wire a SpatialUI text field when the official
    component is available; the `HttpGenerationClient` path is already in place.

## Build and run (needs the PICO SDK environment)

```bash
cd app
./gradlew :core:test                 # JVM tests (needs network for Maven Central)
./gradlew :pico:testDebugUnitTest :pico:assembleDebug
pico-cli app install pico/build/outputs/apk/debug/pico-debug.apk
pico-cli app launch com.sia.stepinside
```

Set up Android Studio, the PICO Emulator and `pico-cli` per the
[official guide](https://developer.picoxr.com/document/spatial-sdk/set-up-development-environment/).

## What was actually verified

### Emulator run (issues #9 and #12), 2027-01-01

Run by @AbhiGurjar0. Host: **MacBook Air, Apple M2, 16 GB, macOS 27**. Emulator version: **PICO Emulator 6.3.1**.
App: the CI debug APK from pull request #37.

| Verification task | Actual result | Notes |
|---|---|---|
| Install and launch | ✅ works | The first build crashed on launch; fixed in #35 |
| Stack Tower, Halving Hall and Room Network | ✅ all three open and can be stepped to the last station | Screenshots are on #9 and #12 |
| Back / Next / Restart / All scenes | ✅ work | |
| Layout | ✅ no shape covers the text or buttons | Scene size fixed in #37 |
| Prompt with the service stopped | ✅ shows an error with Retry and New prompt | |
| Prompt with the service running | ⛔ NOT VERIFIED | Offline showcase only so far |
| Narration audio and props | ⛔ NOT BUILT in the app | |

### First build (issue #9), 2026-12-25

W2.1 (issue #9). Local checks: 2026-12-22, **Ubuntu 24.04 x86_64** sandbox (no `/dev/kvm`, no Android
SDK). Gradle checks: 2026-12-25, GitHub Actions `ubuntu-latest`, JDK 21. Emulator version: **none, no PICO Emulator was available**.

| Verification task | Actual result | Limitations |
|---|---|---|
| `:core` main and test sources, `kotlin.test` suites (`CoreTest`, `EdgeCaseTest`) | ✅ 18/18 pass, including real JSON decoding | Run **outside Gradle**: Kotlin 2.1.20 compiler, kotlinx.serialization 1.7.3 built from its source tag, JUnit console 1.9.1 |
| `app/gradlew` file mode | ✅ `100755` in the Git index | |
| `.github/workflows/app.yml` | ✅ `actionlint` 1.7.7 passes; [first run](https://github.com/RKV-07/sia-picohack/actions/runs/51848107890) green | |
| `./gradlew :core:test :pico:assembleDebug` | ✅ passes in CI | |
| `:pico` compile, `pico-debug.apk` | ✅ compiles; the APK is uploaded as the `pico-debug-apk` artifact | |
| `:pico:testDebugUnitTest` (`TourStateTest`) | Runs in CI on every PR | |
| Emulator install, launch, Stack Tower stations 1–4, screenshot | Done later | See the emulator run above |

### W2 integration check (issue #12), 2026-12-30

Host: **Ubuntu 24.04 x86_64** sandbox. Emulator version: **none**.

| Verification task | Actual result | Limitations |
|---|---|---|
| `pytest service/tests` | ✅ 251 passed, Python 3.12.3 | |
| `mkdocs build --strict` | ✅ passes | |
| Template ids in `pico/src/main` (`grep`) | ✅ no matches | |
| `./gradlew :core:test :pico:assembleDebug` locally | ⛔ NOT RUN | Maven Central, Google Maven, Gradle and PICO repositories unreachable, no Android SDK. CI runs it on the pull request |
| `:core` compiled and tested **outside Gradle** | ✅ 45/45 pass | Kotlin 2.1.20, serialization 1.7.3 built from source, JUnit console 1.9.1. Not a Gradle pass |
| Emulator install, three scenes, Back / Next / Restart, screenshots | Done later | See the emulator run above |

## Layout

```
core/src/main/kotlin/com/sia/core/   Scene, TemplateManifest, SceneLoader, SceneBundle, SceneLayout, SceneFit, Primitives, StationNavigator, AppFlow, GenerationClient
core/src/test/kotlin/com/sia/core/   AppFlowTest, CoreTest, EdgeCaseTest, GenerationClientTest, SceneCompilerTest (read ../../fixtures and ../../schema/templates directly)
pico/src/main/kotlin/com/sia/pico/   Main, platform/, scene/{CompiledScene,TourState}, ui/TourScreen
pico/src/main/AndroidManifest.xml    planar WindowContainer config + INTERNET permission
gradlew, gradle/wrapper/             standard Gradle 8.13 wrapper (from the pico-cli template)
```

## End-to-end (issue #15)

Start the Python service on the host (`uvicorn sia_service.main:app --port 8000`), then run the app in
the PICO Emulator. Pick a prompt on the prompt panel; the app calls `POST /scenes`, validates the
responded scene envelope, and opens the walkable tour. Without the service running, use "Open offline
showcase" to walk any of the bundled scenes.
