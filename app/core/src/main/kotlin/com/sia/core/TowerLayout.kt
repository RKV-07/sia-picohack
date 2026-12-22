package com.sia.core

/** One primitive box the renderer must draw, in tower-local metres (y up, centre position). */
data class TowerComponent(
    val anchor: String,
    val kind: String,
    val position: List<Double>,
    val size: List<Double>,
    /** Index into scene.stations, or null for template geometry no station uses (drawn dimmed). */
    val stationIndex: Int?,
)

object TowerLayout {
    /** Every anchor in the manifest, in tower order; stations are mapped onto their anchors. */
    fun build(scene: Scene, manifest: TemplateManifest): List<TowerComponent> =
        manifest.anchors
            .map { it to manifest.anchorDefinitions.getValue(it) }
            .sortedBy { (_, def) -> def.order }
            .map { (anchor, def) ->
                TowerComponent(
                    anchor, def.kind, def.position, def.size,
                    scene.stations.indexOfFirst { it.anchor == anchor }.takeIf { it >= 0 },
                )
            }
}
