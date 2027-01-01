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

/** A component in view space: arranged by [SceneFit] and centred on the origin. Still in metres. */
data class PlacedComponent(val component: SceneComponent, val position: Vec3, val size: Vec3)

/** The renderer draws [components] under one root scaled uniformly by [scale]. */
data class FittedScene(val scale: Double, val quarterTurn: Boolean, val components: List<PlacedComponent>)

object SceneFit {
    /**
     * Content units inside SpatialView are undocumented. The view is measured from screenshots of the
     * PICO Emulator 6.3.1: 0.56 units were drawn about 840 dp wide, but the space left of the caption
     * text is 544 dp wide and 576 dp high. Change it if the panel sizes in TourScreen change.
     */
    const val MAX_SCALE = 0.25
    val DEFAULT_VIEW = ViewBox(0.32, 0.36, 0.32)

    /** A scene this many times deeper than wide would hide its parts behind each other. */
    private const val CORRIDOR_RATIO = 2.0

    /** A part is raised into view when more than this share of it is behind one other part. */
    private const val MOSTLY_HIDDEN = 0.5

    /** Steepest rise, in metres up per metre of depth. */
    private const val MAX_RISE = 1.0
    private const val EPSILON = 1e-9

    /** Largest uniform scale, up to [maxScale], at which [extent] fits in [view]. Flat axes are ignored. */
    fun scaleFor(extent: Vec3, view: ViewBox = DEFAULT_VIEW, maxScale: Double = MAX_SCALE): Double =
        listOf(extent.x to view.width, extent.y to view.height, extent.z to view.depth)
            .filter { (e, v) -> e.isFinite() && e > EPSILON && v.isFinite() && v > EPSILON }
            .minOfOrNull { (e, v) -> v / e }
            ?.coerceAtMost(maxScale)
            ?: maxScale

    /**
     * Arranges the components so that each can be seen from the front (+z), centres them on the
     * origin and scales them to fit. Components that are not drawable are left out.
     */
    fun fit(components: List<SceneComponent>, view: ViewBox = DEFAULT_VIEW): FittedScene {
        val bounds = SceneBounds.of(components) ?: return FittedScene(MAX_SCALE, false, emptyList())
        val turn = bounds.size.z > CORRIDOR_RATIO * bounds.size.x
        val parts = components.filter { it.isDrawable() }.map {
            PlacedComponent(it, it.position.toVec3(), it.size.toVec3())
        }
        val arranged = raiseHidden(if (turn) turnCorridor(parts) else parts)
        val box = boundsOf(arranged)
        val c = box.center
        val centred = arranged.map {
            it.copy(position = Vec3(it.position.x - c.x, it.position.y - c.y, it.position.z - c.z))
        }
        return FittedScene(scaleFor(box.size, view), turn, centred)
    }

    /**
     * Lays a corridor out from left to right. Each part keeps facing the viewer, so a thin door shows
     * its front. If parts would then touch, the whole corridor is turned 90 degrees instead.
     */
    private fun turnCorridor(parts: List<PlacedComponent>): List<PlacedComponent> {
        val facing = parts.map { it.copy(position = Vec3(it.position.z, it.position.y, -it.position.x)) }
        val touching = facing.indices.any { i ->
            (i + 1 until facing.size).any { j -> overlapX(facing[i], facing[j]) > EPSILON && overlapY(facing[i], facing[j]) > EPSILON }
        }
        return if (touching) facing.map { it.copy(size = Vec3(it.size.z, it.size.y, it.size.x)) } else facing
    }

    /**
     * If a part is mostly hidden behind another, raises every part in proportion to its depth, like
     * rows of seats, just enough to show the hidden ones. Otherwise nothing moves.
     */
    private fun raiseHidden(parts: List<PlacedComponent>): List<PlacedComponent> {
        val rise = parts.maxOfOrNull { back -> parts.maxOf { front -> riseToShow(back, front) } } ?: 0.0
        if (rise <= 0.0) return parts
        return parts.map { it.copy(position = it.position.copy(y = it.position.y - rise * it.position.z)) }
    }

    /** Rise per metre of depth that lifts [back] clear of [front]; 0 if it is not mostly hidden. */
    private fun riseToShow(back: PlacedComponent, front: PlacedComponent): Double {
        val depth = front.position.z - back.position.z
        if (depth <= EPSILON) return 0.0
        val covered = overlapX(back, front) * overlapY(back, front) / (back.size.x * back.size.y)
        if (covered <= MOSTLY_HIDDEN) return 0.0
        val clear = (back.size.y + front.size.y) / 2 - (back.position.y - front.position.y)
        return (clear / depth).coerceAtMost(MAX_RISE)
    }

    private fun overlapX(a: PlacedComponent, b: PlacedComponent) =
        overlap(a.position.x, a.size.x, b.position.x, b.size.x)

    private fun overlapY(a: PlacedComponent, b: PlacedComponent) =
        overlap(a.position.y, a.size.y, b.position.y, b.size.y)

    private fun overlap(p: Double, sizeP: Double, q: Double, sizeQ: Double) =
        (minOf(p + sizeP / 2, q + sizeQ / 2) - maxOf(p - sizeP / 2, q - sizeQ / 2)).coerceAtLeast(0.0)

    private fun boundsOf(parts: List<PlacedComponent>) = SceneBounds(
        Vec3(
            parts.minOf { it.position.x - it.size.x / 2 },
            parts.minOf { it.position.y - it.size.y / 2 },
            parts.minOf { it.position.z - it.size.z / 2 },
        ),
        Vec3(
            parts.maxOf { it.position.x + it.size.x / 2 },
            parts.maxOf { it.position.y + it.size.y / 2 },
            parts.maxOf { it.position.z + it.size.z / 2 },
        ),
    )

    private fun List<Double>.toVec3() = Vec3(this[0], this[1], this[2])
}
