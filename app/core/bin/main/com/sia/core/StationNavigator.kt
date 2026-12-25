package com.sia.core

/** Caption shown in the narration panel. */
data class Caption(val label: String, val say: String, val position: Int, val total: Int)

/**
 * Pure station-stepping state. The UI layer calls [next]/[previous] from a pinch or a button
 * and re-reads [caption]. No SDK types, so it is unit-testable.
 */
class StationNavigator(private val scene: Scene) {
    init { require(scene.stations.isNotEmpty()) { "Scene has no stations" } }

    var index: Int = 0
        private set

    val current: Station get() = scene.stations[index]
    val hasNext: Boolean get() = index < scene.stations.lastIndex
    val hasPrevious: Boolean get() = index > 0
    val size: Int get() = scene.stations.size
    val isLast: Boolean get() = !hasNext

    fun caption(): Caption = Caption(current.label, current.say, index + 1, scene.stations.size)

    /** Advances one station. Returns false (and stays put) at the last station. */
    fun next(): Boolean = hasNext.also { if (it) index++ }

    fun previous(): Boolean = hasPrevious.also { if (it) index-- }

    fun restart() { index = 0 }
}
