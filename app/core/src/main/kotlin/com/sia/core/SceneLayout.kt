package com.sia.core

/** One anchor the renderer must draw, in template-local metres (y up, centre position). */
data class SceneComponent(
    val anchor: String,
    val kind: String,
    val position: List<Double>,
    val size: List<Double>,
    /** Index into scene.stations, or null for template geometry no station uses (drawn dimmed). */
    val stationIndex: Int?,
)

/** How a component is highlighted while the tour is at a given station. */
enum class VisualState { CURRENT, VISITED, UPCOMING, UNUSED }

fun SceneComponent.stateAt(currentStation: Int): VisualState = when {
    stationIndex == null -> VisualState.UNUSED
    stationIndex == currentStation -> VisualState.CURRENT
    stationIndex < currentStation -> VisualState.VISITED
    else -> VisualState.UPCOMING
}

object SceneLayout {
    /** Every anchor in the manifest, in manifest order; stations are mapped onto their anchors. */
    fun build(scene: Scene, manifest: TemplateManifest): List<SceneComponent> =
        manifest.anchors
            .map { it to manifest.anchorDefinitions.getValue(it) }
            .sortedBy { (_, def) -> def.order }
            .map { (anchor, def) ->
                SceneComponent(
                    anchor, def.kind, def.position, def.size,
                    scene.stations.indexOfFirst { it.anchor == anchor }.takeIf { it >= 0 },
                )
            }
}
