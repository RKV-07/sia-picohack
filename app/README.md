# PICO app (Kotlin)

Client for stages 5–8 of the pipeline. Gradle multi-project:

| Module | What | Status |
|---|---|---|
| `:core` | Plain-JVM logic: DSL models, strict parser + validation, `StationNavigator`, `TowerLayout`, `SceneBundle` | Compiles and logic **run** under Kotlin 2.5.0 with stand-in libs (see below); Gradle tests not run |
| `:pico` | The PICO app: Spatial SDK + SpatialUI in `PicoTheme`, primitive 3D tower, caption panel, Next/Back/Restart buttons | **Written, not compiled, not run** |

Spatial SDK **6.3.4**, Gradle 8.13, AGP 8.13.2, Kotlin 2.1.20, JDK 21: all taken from real PICO sample projects.
See **[PICO_SDK_NOTES.md](PICO_SDK_NOTES.md)** for versions, sources, emulator/Linux findings and the
evidence for every SDK call.

## How it works

1. `:pico` copies `fixtures/stack_tower.recursion_fact4.json` and `schema/templates/stack_tower.manifest.json`
   into the app's assets at build time (`syncSceneAssets` in `pico/build.gradle.kts`). There is one
   committed copy of each file; the same files are what the Python service returns.
2. `TourScreen` calls `SceneBundle.load { context.assets… }`, which parses the scene, picks
   `<template>.manifest.json`, validates both, and never throws (a bad asset renders an error panel).
3. `TowerLayout` maps each manifest anchor to a box; `TowerScene` draws one primitive cylinder per anchor
   (current = amber, visited = blue, upcoming = grey, anchors no station uses = dark).
4. `CaptionPanel` shows the current station's `label` and `say`; **Next station / Back / Restart**
   (SpatialUI `Button`s, pressable by controller ray or hand pinch) call `TourState`, which wraps `StationNavigator`.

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

| Check | Result |
|---|---|
| `:core` main + test sources compile (Kotlin 2.5.0, `kotlinx.serialization` and `kotlin.test` replaced by tiny stand-ins) | ✅ |
| 12 logic checks run on the JVM (validation limits, code-point labels, Unicode whitespace, manifest checks, bundle error handling, navigator boundaries, layout), data generated from the real fixture and manifest | ✅ all pass |
| `:core` JSON **decoding** and the real `kotlin.test` suites under Gradle | ⛔ not run (Maven Central unreachable) |
| `:pico` compile, unit test, APK build | ⛔ not run (Gradle/Maven/Google/Volcengine hosts unreachable, no Android SDK) |
| Emulator smoke test (4 stations with captions) | ⛔ not run |
| Every SDK import and call form matches real official/community 6.3.4 code | ✅ static cross-check (see notes) |

Treat `:pico` as **unverified until `./gradlew :pico:assembleDebug` succeeds**; the first emulator
run will most likely need the small tuning items in `PICO_SDK_NOTES.md` (scale, planar vs volumetric).

## Layout

```
core/src/main/kotlin/com/sia/core/   Scene, TemplateManifest, SceneLoader, SceneBundle, StationNavigator, TowerLayout
core/src/test/kotlin/com/sia/core/   CoreTest, EdgeCaseTest (read ../../fixtures and ../../schema/templates directly)
pico/src/main/kotlin/com/sia/pico/   Main, platform/, scene/{TowerScene,TourState}, ui/TourScreen
pico/src/main/AndroidManifest.xml    planar WindowContainer config
gradlew, gradle/wrapper/             standard Gradle 8.13 wrapper (from the pico-cli template)
```
