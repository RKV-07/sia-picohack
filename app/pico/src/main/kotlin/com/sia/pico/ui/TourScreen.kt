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
import com.sia.core.AppFlow
import com.sia.core.Cancellation
import com.sia.core.HttpGenerationClient
import com.sia.core.SceneBundle
import com.sia.core.SceneComponent
import com.sia.core.SceneEnvelope
import com.sia.core.SceneGenerator
import com.sia.core.SceneLayout
import com.sia.core.Screen
import com.sia.core.TemplateManifest
import com.sia.pico.scene.CompiledScene
import com.sia.pico.scene.TourState
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlin.concurrent.thread

/** Where the generation service runs (10.0.2.2 is the host machine from the Android/PICO emulator). */
private const val DEFAULT_SERVICE_URL = "http://10.0.2.2:8000"

/** Example prompts so the flow works before a SpatialUI text input is wired up. */
private val EXAMPLE_PROMPTS = listOf(
    "How does recursion work?",
    "How does binary search work?",
    "How does breadth-first search work?",
)

/** Scenes per picker page, so the list always fits the window without scrolling. */
private const val SCENES_PER_PAGE = 5

private class PickerEntry(val name: String, val title: String, val result: SceneBundle.Result)

private class PendingRequest(val job: Job, val cancellation: Cancellation) {
    fun cancel() {
        job.cancel()
        // Closing a socket is I/O: keep it off the UI thread.
        thread { cancellation.cancel() }
    }
}

/** Prompt panel -> HTTP `/scenes` -> tour, or scene picker -> tour for the bundled fixtures. */
@Composable
fun TourScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val readAsset: (String) -> String = remember {
        { name ->
            context.assets.open(SceneBundle.assetPath(name)).bufferedReader(Charsets.UTF_8).use { it.readText() }
        }
    }
    val entries = remember {
        SceneBundle.list { directory -> context.assets.list(directory)?.toList().orEmpty() }.map { name ->
            val result = SceneBundle.load(readAsset, name)
            val title = if (result is SceneBundle.Result.Loaded) result.scene.concept else "$name (unavailable)"
            PickerEntry(name, title, result)
        }
    }
    val generator: SceneGenerator = remember {
        HttpGenerationClient(
            baseUrl = DEFAULT_SERVICE_URL,
            readManifest = { templateId -> SceneBundle.readManifest(readAsset, templateId) },
        )
    }
    val scope = rememberCoroutineScope()
    var flow by remember { mutableStateOf(AppFlow()) }
    var pending by remember { mutableStateOf<PendingRequest?>(null) }
    DisposableEffect(Unit) { onDispose { pending?.cancel() } }

    fun generate(text: String) {
        val next = flow.startGeneration(text)
        if (next === flow) return
        val request = next.screen as? Screen.Generating ?: return
        flow = next
        val cancellation = Cancellation()
        val job = scope.launch {
            val result = withContext(Dispatchers.IO) { generator.generate(request.prompt, cancellation) }
            flow = flow.finishGeneration(request.ticket, result)
        }
        pending = PendingRequest(job, cancellation)
    }

    fun cancelGeneration() {
        pending?.cancel()
        pending = null
        flow = flow.cancelGeneration()
    }

    when (val current = flow.screen) {
        is Screen.Prompt -> PromptPanel(
            onGenerate = ::generate,
            onShowcase = { flow = flow.openPicker() },
            showcaseAvailable = entries.isNotEmpty(),
            modifier = modifier.padding(32.dp),
        )

        is Screen.Picker -> ScenePicker(
            entries = entries,
            error = current.error,
            onSelect = { flow = flow.select(it.result) },
            onBack = { flow = flow.showPrompt() },
            modifier = modifier.padding(32.dp),
        )

        is Screen.Generating -> Column(modifier.padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Building your scene…", style = PicoTheme.typography.titleLarge)
            Text("Prompt: \"${current.prompt}\"", style = PicoTheme.typography.bodyMedium)
            Button(
                onClick = ::cancelGeneration,
                modifier = Modifier.semantics { contentDescription = "cancel_generation_button" },
            ) { Text("Cancel") }
        }

        is Screen.Failed -> Column(modifier.padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Could not generate the scene", style = PicoTheme.typography.titleLarge)
            Text(current.message, style = PicoTheme.typography.bodyMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(
                    onClick = { generate(current.prompt) },
                    modifier = Modifier.semantics { contentDescription = "retry_button" },
                ) { Text("Retry") }
                Button(
                    onClick = { flow = flow.showPrompt() },
                    modifier = Modifier.semantics { contentDescription = "new_prompt_button" },
                ) { Text("New prompt") }
            }
        }

        is Screen.Tour -> TourContent(
            current.envelope,
            current.manifest,
            note = current.note,
            onNewPrompt = { flow = flow.showPrompt() },
            onScenes = { flow = flow.openPicker() },
            modifier = modifier,
        )
    }
}

@Composable
private fun ScenePicker(
    entries: List<PickerEntry>,
    error: String?,
    onSelect: (PickerEntry) -> Unit,
    onBack: () -> Unit,
    modifier: Modifier = Modifier,
) {
    var page by remember { mutableStateOf(0) }
    val pages = entries.chunked(SCENES_PER_PAGE)
    Column(modifier, verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("Choose a scene", style = PicoTheme.typography.titleLarge)
        if (error != null) Text(error, style = PicoTheme.typography.bodyMedium)
        if (entries.isEmpty()) Text("No bundled scenes found.", style = PicoTheme.typography.bodyMedium)
        pages.getOrNull(page).orEmpty().forEach { entry ->
            Button(
                onClick = { onSelect(entry) },
                modifier = Modifier.semantics { contentDescription = "scene_${entry.name}" },
            ) { Text(entry.title) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Button(
                onClick = onBack,
                modifier = Modifier.semantics { contentDescription = "picker_back_button" },
            ) { Text("Back") }
            if (pages.size > 1) {
                Button(
                    onClick = { page = (page + 1) % pages.size },
                    modifier = Modifier.semantics { contentDescription = "picker_more_button" },
                ) { Text("More scenes (${page + 1}/${pages.size})") }
            }
        }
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
    onScenes: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val scene = envelope.scene
    val tour = remember(scene) { TourState(scene) }
    val layout = remember(scene, manifest) { SceneLayout.build(scene, manifest) }
    Row(modifier.padding(32.dp), horizontalArrangement = Arrangement.spacedBy(32.dp)) {
        SceneView(layout, stationIndex = { tour.index }, modifier = Modifier.weight(1f).fillMaxHeight())
        CaptionPanel(scene.concept, tour, note, onNewPrompt, onScenes, Modifier.width(440.dp))
    }
}

/** Primitive-geometry scene inside a SpatialView. [stationIndex] is read inside `update` so state changes re-render. */
@Composable
private fun SceneView(layout: List<SceneComponent>, stationIndex: () -> Int, modifier: Modifier = Modifier) {
    val compiled = remember(layout) { CompiledScene(layout) }
    DisposableEffect(compiled) { onDispose { compiled.close() } }
    SpatialView(
        modifier = modifier.requiredDepth(400.dp),
        initial = { content, _ ->
            content.addEntity(compiled.create())
            compiled.render(stationIndex())
        },
        update = { _, _ -> compiled.render(stationIndex()) },
    )
}

/** Caption panel: current station label + say, with Back / Next / Restart SpatialUI buttons. */
@Composable
private fun CaptionPanel(
    concept: String,
    tour: TourState,
    note: String?,
    onNewPrompt: () -> Unit,
    onScenes: () -> Unit,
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
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Button(
                onClick = onScenes,
                modifier = Modifier.semantics { contentDescription = "all_scenes_button" },
            ) { Text("All scenes") }
            Button(
                onClick = onNewPrompt,
                modifier = Modifier.semantics { contentDescription = "new_prompt_button" },
            ) { Text("New prompt") }
        }
    }
}
