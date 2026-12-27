package com.sia.core

data class Vec3(val x: Double, val y: Double, val z: Double)

/** Axis-aligned bounds in template-local metres. */
data class SceneBounds(val min: Vec3, val max: Vec3) {
    val center: Vec3 get() = Vec3((min.x + max.x) / 2, (min.y + max.y) / 2, (min.z + max.z) / 2)
    val size: Vec3 get() = Vec3(max.x - min.x, max.y - min.y, max.z - min.z)

    companion object {
        /** Bounds of every drawable component (position +/- size / 2), or null if there is none. */
        fun of(components: List<SceneComponent>): SceneBounds? {
            val boxes = components.filter { it.isDrawable() }.map { c ->
                DoubleArray(3) { c.position[it] - c.size[it] / 2 } to DoubleArray(3) { c.position[it] + c.size[it] / 2 }
            }
            if (boxes.isEmpty()) return null
            fun low(axis: Int) = boxes.minOf { it.first[axis] }
            fun high(axis: Int) = boxes.maxOf { it.second[axis] }
            return SceneBounds(Vec3(low(0), low(1), low(2)), Vec3(high(0), high(1), high(2)))
        }
    }
}

/** Finite 3-component position and finite, positive 3-component size. */
fun SceneComponent.isDrawable(): Boolean =
    position.size == 3 && size.size == 3 &&
        position.all { it.isFinite() } && size.all { it.isFinite() && it > 0.0 }

/** Space the scene must fit in, in SpatialView content units. */
data class ViewBox(val width: Double, val height: Double, val depth: Double)

/** A component in view space: centred on the origin and possibly turned. Still in metres. */
data class PlacedComponent(val component: SceneComponent, val position: Vec3, val size: Vec3)

/** The renderer draws [components] under one root scaled uniformly by [scale]. */
data class FittedScene(val scale: Double, val quarterTurn: Boolean, val components: List<PlacedComponent>)

object SceneFit {
    /**
     * Content units inside SpatialView are undocumented, so these are calibrated on the W2.1 values
     * and NOT verified on a device: a scene never gets bigger than the previous fixed scale.
     */
    const val MAX_SCALE = 0.25
    val DEFAULT_VIEW = ViewBox(0.56, 0.56, 0.56)

    /** A scene this many times deeper than wide would hide its parts behind each other. */
    private const val CORRIDOR_RATIO = 2.0
    private const val EPSILON = 1e-9

    /** Largest uniform scale, up to [maxScale], at which [extent] fits in [view]. Flat axes are ignored. */
    fun scaleFor(extent: Vec3, view: ViewBox = DEFAULT_VIEW, maxScale: Double = MAX_SCALE): Double =
        listOf(extent.x to view.width, extent.y to view.height, extent.z to view.depth)
            .filter { (e, v) -> e.isFinite() && e > EPSILON && v.isFinite() && v > EPSILON }
            .minOfOrNull { (e, v) -> v / e }
            ?.coerceAtMost(maxScale)
            ?: maxScale

    /**
     * Centres the components on the origin and scales them to fit. A corridor (much deeper than wide)
     * is turned 90 degrees about the y axis, so that its depth runs left to right.
     * Components that are not drawable are left out.
     */
    fun fit(components: List<SceneComponent>, view: ViewBox = DEFAULT_VIEW): FittedScene {
        val bounds = SceneBounds.of(components) ?: return FittedScene(MAX_SCALE, false, emptyList())
        val c = bounds.center
        val extent = bounds.size
        val turn = extent.z > CORRIDOR_RATIO * extent.x
        val placed = components.filter { it.isDrawable() }.map {
            val x = it.position[0] - c.x
            val y = it.position[1] - c.y
            val z = it.position[2] - c.z
            val (sx, sy, sz) = it.size
            if (turn) PlacedComponent(it, Vec3(z, y, -x), Vec3(sz, sy, sx))
            else PlacedComponent(it, Vec3(x, y, z), Vec3(sx, sy, sz))
        }
        val viewExtent = if (turn) Vec3(extent.z, extent.y, extent.x) else extent
        return FittedScene(scaleFor(viewExtent, view), turn, placed)
    }
}
