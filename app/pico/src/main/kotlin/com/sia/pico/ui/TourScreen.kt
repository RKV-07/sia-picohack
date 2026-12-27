package com.sia.pico.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.layout.requiredDepth
import com.sia.core.GenerationResult
import com.sia.core.HttpGenerationClient
import com.sia.core.SceneBundle
import com.sia.core.SceneEnvelope
import com.sia.core.SceneGenerator
import com.sia.core.SceneLoader
import com.sia.core.TemplateManifest
import com.sia.core.TowerComponent
import com.sia.core.TowerLayout
import com.sia.pico.scene.TourState
import com.sia.pico.scene.TowerScene
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Where the generation service runs (10.0.2.2 is the host machine from the Android/PICO emulator). */
private const val DEFAULT_SERVICE_URL = "http://10.0.2.2:8000"

/** Example prompts so the flow works before a SpatialUI text input is wired up. */
private val EXAMPLE_PROMPTS = listOf(
    "How does recursion work?",
    "How does binary search work?",
    "How does breadth-first search work?",
)

private sealed interface ScreenState {
    data object Prompt : ScreenState
    data class Generating(val prompt: String) : ScreenState
    data class Tour(val envelope: SceneEnvelope, val manifest: TemplateManifest, val note: String? = null) : ScreenState
    data class Error(val prompt: String, val message: String) : ScreenState
}

/** Prompt panel -> HTTP `/scenes` -> tour, with the bundled fixture as an offline showcase. */
@Composable
fun TourScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val bundle = remember {
        SceneBundle.load({ name -> context.assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() } })
    }
    val readManifest: (String) -> TemplateManifest = remember {
        { templateId ->
            if (!Regex("^[a-z][a-z0-9_]*$").matches(templateId)) {
                throw IllegalArgumentException("Bad template id $templateId")
            }
            val name = SceneBundle.manifestAssetName(templateId)
            SceneLoader.parseManifest(context.assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() })
        }
    }
    val generator: SceneGenerator = remember {
        HttpGenerationClient(baseUrl = DEFAULT_SERVICE_URL, readManifest = readManifest)
    }
    val scope = rememberCoroutineScope()
    var state by remember { mutableStateOf<ScreenState>(ScreenState.Prompt) }

    fun generate(text: String) {
        val trimmed = text.trim()
        if (trimmed.isEmpty()) return
        state = ScreenState.Generating(trimmed)
        scope.launch {
            state = withContext(Dispatchers.IO) {
                when (val result = generator.generate(trimmed)) {
                    is GenerationResult.Success -> ScreenState.Tour(result.envelope, result.manifest)
                    is GenerationResult.Failure -> ScreenState.Error(trimmed, result.message)
                }
            }
        }
    }

    when (val current = state) {
        is ScreenState.Prompt -> PromptPanel(
            onGenerate = ::generate,
            onShowcase = {
                if (bundle is SceneBundle.Result.Loaded) {
                    val envelope = SceneEnvelope(
                        scene = bundle.scene,
                        assets = emptyMap(),
                        source = "fallback",
                        traceId = "offline-showcase",
                    )
                    state = ScreenState.Tour(envelope, bundle.manifest, note = "Offline showcase scene")
                }
            },
            showcaseAvailable = bundle is SceneBundle.Result.Loaded,
            modifier = modifier.padding(32.dp),
        )

        is ScreenState.Generating -> Column(modifier.padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Building your scene…", style = PicoTheme.typography.titleLarge)
            Text("Prompt: \"${current.prompt}\"", style = PicoTheme.typography.bodyMedium)
        }

        is ScreenState.Error -> Column(modifier.padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Could not generate the scene", style = PicoTheme.typography.titleLarge)
            Text(current.message, style = PicoTheme.typography.bodyMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(
                    onClick = { generate(current.prompt) },
                    modifier = Modifier.semantics { contentDescription = "retry_button" },
                ) { Text("Retry") }
                Button(
                    onClick = { state = ScreenState.Prompt },
                    modifier = Modifier.semantics { contentDescription = "new_prompt_button" },
                ) { Text("New prompt") }
            }
        }

        is ScreenState.Tour -> TourContent(
            current.envelope,
            current.manifest,
            note = current.note,
            onNewPrompt = { state = ScreenState.Prompt },
            modifier = modifier,
        )
    }
}

@Composable
private fun PromptPanel(
    onGenerate: (String) -> Unit,
    onShowcase: () -> Unit,
    showcaseAvailable: Boolean,
    modifier: Modifier = Modifier,
) {
    Column(modifier, verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("Step Inside the Answer", style = PicoTheme.typography.titleLarge)
        Text("Pick a concept and walk through it in 3D.", style = PicoTheme.typography.bodyMedium)
        // Prompt buttons use the verified SpatialUI Button; a typed text input needs the official
        // SpatialUI text field component (not present in the 6.3.4 samples I could read).
        EXAMPLE_PROMPTS.forEachIndexed { i, text ->
            Button(
                onClick = { onGenerate(text) },
                modifier = Modifier.semantics { contentDescription = "prompt_$i" },
            ) { Text(text) }
        }
        if (showcaseAvailable) {
            Button(
                onClick = onShowcase,
                modifier = Modifier.semantics { contentDescription = "offline_showcase_button" },
            ) { Text("Open offline showcase") }
        }
    }
}

@Composable
private fun TourContent(
    envelope: SceneEnvelope,
    manifest: TemplateManifest,
    note: String?,
    onNewPrompt: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val scene = envelope.scene
    val tour = remember(scene) { TourState(scene) }
    val layout = remember(scene) { TowerLayout.build(scene, manifest) }
    Row(modifier.padding(32.dp), horizontalArrangement = Arrangement.spacedBy(32.dp)) {
        TowerView(layout, stationIndex = { tour.index }, modifier = Modifier.weight(1f).fillMaxHeight())
        CaptionPanel(scene.concept, tour, note, onNewPrompt, Modifier.width(440.dp))
    }
}

/** Primitive-geometry tower inside a SpatialView. [stationIndex] is read inside `update` so state changes re-render. */
@Composable
private fun TowerView(layout: List<TowerComponent>, stationIndex: () -> Int, modifier: Modifier = Modifier) {
    val tower = remember(layout) { TowerScene(layout) }
    DisposableEffect(tower) { onDispose { tower.close() } }
    SpatialView(
        modifier = modifier.requiredDepth(400.dp),
        initial = { content, _ ->
            content.addEntity(tower.create())
            tower.render(stationIndex())
        },
        update = { _, _ -> tower.render(stationIndex()) },
    )
}

/** Caption panel: current station label + say, with Back / Next / Restart SpatialUI buttons. */
@Composable
private fun CaptionPanel(
    concept: String,
    tour: TourState,
    note: String?,
    onNewPrompt: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val caption = tour.caption
    Column(modifier, verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(concept, style = PicoTheme.typography.titleLarge)
        if (note != null) Text(note, style = PicoTheme.typography.bodyMedium)
        Text("Station ${caption.position} of ${caption.total}", style = PicoTheme.typography.bodyMedium)
        Text(caption.label, style = PicoTheme.typography.titleLarge)
        Text(caption.say, style = PicoTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Button(
                onClick = tour::previous,
                enabled = tour.hasPrevious,
                modifier = Modifier.semantics { contentDescription = "previous_station_button" },
            ) { Text("Back") }
            Button(
                onClick = tour::next,
                enabled = tour.hasNext,
                modifier = Modifier.semantics { contentDescription = "next_station_button" },
            ) { Text("Next station") }
            Button(
                onClick = tour::restart,
                enabled = tour.hasPrevious,
                modifier = Modifier.semantics { contentDescription = "restart_button" },
            ) { Text("Restart") }
            Button(
                onClick = onNewPrompt,
                modifier = Modifier.semantics { contentDescription = "new_prompt_button" },
            ) { Text("New prompt") }
        }
    }
}
