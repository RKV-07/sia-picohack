package com.sia.pico.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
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
import com.sia.core.SceneBundle
import com.sia.core.TowerComponent
import com.sia.core.TowerLayout
import com.sia.pico.scene.TourState
import com.sia.pico.scene.TowerScene

/** Loads the bundled fixture from assets and shows either the tour or a readable error. */
@Composable
fun TourScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val result = remember {
        SceneBundle.load({ name -> context.assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() } })
    }
    when (result) {
        is SceneBundle.Result.Loaded -> TourContent(result, modifier)
        is SceneBundle.Result.Failed ->
            Column(modifier.padding(32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Could not load the scene", style = PicoTheme.typography.titleLarge)
                Text(result.message, style = PicoTheme.typography.bodyMedium)
            }
    }
}

@Composable
private fun TourContent(loaded: SceneBundle.Result.Loaded, modifier: Modifier) {
    val tour = remember(loaded) { TourState(loaded.scene) }
    val layout = remember(loaded) { TowerLayout.build(loaded.scene, loaded.manifest) }
    Row(modifier.padding(32.dp), horizontalArrangement = Arrangement.spacedBy(32.dp)) {
        TowerView(layout, stationIndex = { tour.index }, modifier = Modifier.weight(1f).fillMaxHeight())
        CaptionPanel(loaded.scene.concept, tour, Modifier.width(440.dp))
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
private fun CaptionPanel(concept: String, tour: TourState, modifier: Modifier = Modifier) {
    val caption = tour.caption
    Column(modifier, verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(concept, style = PicoTheme.typography.titleLarge)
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
    }
}
