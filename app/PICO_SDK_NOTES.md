# PICO Spatial SDK: verified setup and API reference

Everything below was read from real source code, not from memory. The official docs site
(`developer.picoxr.com`, `picospaceprogram.com`) was **not reachable** from the build environment, so
these notes come from public GitHub repositories. Confidence is stated per item.

## Sources

| Tag | Repository | What it is |
|---|---|---|
| **OFFICIAL** | `Pico-Developer/PICO-Spatial-SDK-Sample-SpatialUI` | Official sample, SDK BOM **6.3.4** |
| **OFFICIAL** | `Pico-Developer/PICO-Spatial-SDK-Sample-WelcomeSpace` | Official sample (ECS, `SpatialView`, volumetric containers) |
| **OFFICIAL** | `Pico-Developer/PICO-Spatial-SDK-Samples` | Official index README (emulator workflow) |
| community | `riba2534/pico-apps` (`HelloPico`, others) | Apps on SDK **6.3.4**; `HelloPico` is the unmodified `pico-cli` planar template |
| community | `JoeyXYi/pico-spatial-sdk-test-demo` | SDK **6.0.0** only; used to see the call shape, never relied on alone |

## Versions and requirements

| Item | Value | Source |
|---|---|---|
| Spatial SDK | BOM `com.pico.spatial:bom:6.3.4` | OFFICIAL, HelloPico |
| Maven repo | `https://artifact.bytedance.com/repository/Volcengine` (plus Google, Maven Central) | OFFICIAL settings.gradle.kts |
| Gradle / AGP / Kotlin | 8.13 / 8.13.2 / 2.1.20 (`pico-cli` template). The older official sample uses 8.10.2 / 8.8.2 / 2.0.0 | HelloPico, SpatialUI sample |
| JDK | 21 (`pico-cli` bundles JDK 21.0.13.1) | HelloPico README |
| Android | `compileSdk`/`minSdk`/`targetSdk` 35, ABI `arm64-v8a`, Java 11 source level | both |
| OS on device | PICO OS 6.3+ | HelloPico README |
| SDK artifacts | `com.pico.spatial.core:core`, `com.pico.spatial.ui:{platform,foundation,design}` (versions from the BOM) | OFFICIAL libs.versions.toml |
| UI rule | SpatialUI in `PicoTheme`; no `androidx.compose.material*` | HelloPico `AGENTS.md`, project constraints |

## Emulator and host OS

- **Emulator (OFFICIAL):** Android Studio → Device Manager → *Add a new device* → *Create a PICO Emulator* → start it → Run. Samples run on the emulator except Spatial Mesh and Spatial ML.
- **`pico-cli` (community, observed commands):** `pico-cli project create --sdk-type spatial --template planar|stage`, `pico-cli device list` (emulator shows as `emulator-5554`), `pico-cli app install <apk>`, `pico-cli app launch <package>`, `pico-cli app watch-crash <package>`, `pico-cli capture screenshot --spatial`.
- **Linux support: NOT confirmed.** No source I could read states supported host OSes. Every concrete `pico-cli` environment seen was macOS (`.../jdk-21.0.13.1+2/Contents/Home`), and Gradle also works on Windows (`gradlew.bat`). The authority is the official setup guide:
  `https://developer.picoxr.com/document/spatial-sdk/set-up-development-environment/`.
  Until someone reads it, treat a **macOS machine with Android Studio** as the known-good fallback.
- **Known to work (2027-01-01):** MacBook Air M2, 16 GB, macOS 27, PICO Emulator 6.3.1, set up with `pico-cli`. If `pico-cli emulator doctor` keeps reporting that `PICO_HOME` is not configured, create `~/Library/PICO/sdk` and export `PICO_HOME` with that path.
- CI signs every debug APK with a new key, so run `adb uninstall com.sia.stepinside` before installing a newer one.
- The app is arm64-only (`abiFilters`), as in the templates. Whether the PICO Emulator image runs on an x86-64 Linux host is unknown.

## API evidence for the code in `pico/`

"OFFICIAL" = appears in the official 6.3.4 samples. "community" = appears only in community code (6.3.4 unless noted).

| API used | Where in our code | Evidence |
|---|---|---|
| `launch(::mainApp)`, `SpatialAppScope`, `DefaultWindowContainer { PicoTheme { … } }`, `Modifier.windowConstraints(minWidth, minHeight)` | `Main.kt`, `SpatialApplication.kt` | OFFICIAL |
| `SpatialLaunchActivity` | `LaunchActivity.kt` | OFFICIAL |
| `PicoTheme.typography.titleLarge/bodyMedium`, `Text`, `Button(onClick, enabled, modifier) { }` | `TourScreen.kt` | OFFICIAL (`Button(enabled=, onClick=)` exact form also in community 6.0.0) |
| `SpatialView(modifier, initial = { content, _ -> }, update = { content, _ -> })`, `content.addEntity` | `TourScreen.kt` | OFFICIAL (inside a **volumetric** container) |
| `Modifier.requiredDepth(Dp)` | `TourScreen.kt` | OFFICIAL (on `SpatialModelView` in a planar page) |
| `Entity()`, `components[TransformComponent::class.java]?.setPosition/setScaleVector(Vector3)`, `entity.destroy()` | `CompiledScene.kt` | OFFICIAL |
| `ModelEntity(mesh, material)`, `setName`, `addChild` | `CompiledScene.kt` | community |
| `MeshResource.createCylinder(height, radius)` | `CompiledScene.kt` | community (6.3.4) |
| `UnlitMaterial.create(BlendingMode.OPAQUE)`, `setBaseColor(Color4)`, `Color4(r,g,b,a)`, `.close()` | `CompiledScene.kt` | community (6.3.4) |
| manifest meta-data `pico.spatial.windowcontainer.*` | `AndroidManifest.xml` | OFFICIAL / HelloPico (documented values) |

**Deliberately not used:** `MeshResource.createBox` (seen only on SDK 6.0.0, not in any 6.3.4 code, so the tower uses cylinders); any tap/pinch gesture API (the official samples only show `detectSpatialDragGesture` / `detectSpatialScaleGesture`). Navigation uses SpatialUI **buttons**; the HelloPico README documents that controller ray or **hand pinch** presses SpatialUI buttons, so pinch works through the button, not through a custom gesture API.

## Runtime risks, checked in PICO Emulator 6.3.1 (2027-01-01)

1. **`SpatialView` inside a planar `DefaultWindowContainer`.** Works: the scenes appear. The official 3D examples place `SpatialView` in a volumetric container; `ItemModelCard` (planar) uses `SpatialModelView`. If a scene ever does not appear, switch `Main.kt` to the official volumetric pattern (`WindowContainer(form = Form.Volumetric, defaultSize = WindowContainerSize(w, h, depth), …)` with `Modifier.windowConstraints(width, height, depth)`).
2. **Content-space scale.** In PICO Emulator 6.3.1, 0.56 units were drawn about 840 dp wide, which covered the caption text. `SceneFit.DEFAULT_VIEW` is now 0.32 × 0.36 × 0.32; all three scenes fit at this size.
3. **Cylinder axis.** Confirmed y-up, matching the manifest's y-up layout.
4. **No launcher icon / backup rules** in the manifest (the templates include them; they are not required to build, but the PICO launcher may show a default icon).
5. `Button`'s `modifier` parameter and `semantics { contentDescription }` follow the official `ItemModelCard` usage.

## W2.1 changes to SDK calls (issue #9)

| Previous call | Replacement | Source | Reason |
|---|---|---|---|
| none | none | n/a | `:pico` compiled unchanged in [CI](https://github.com/RKV-07/sia-picohack/actions/runs/51848107890), so no call had to change |

Static re-check against the official samples `PICO-Spatial-SDK-Sample-SpatialUI` (commit `38b48fc`) and
`PICO-Spatial-SDK-Sample-WelcomeSpace` (commit `367d52a`): the app entry calls, `SpatialLaunchActivity`,
`SpatialView`, `requiredDepth`, `setScaleVector` and the Compose exclusions appear there. `ModelEntity`,
`MeshResource.createCylinder`, `UnlitMaterial` and `Color4` do **not**, so they rest on community
code. They compile against 6.3.4, and the emulator run drew them correctly.
