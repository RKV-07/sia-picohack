package com.sia.core

/**
 * Meshes the renderer can build. Only the cylinder: it is the one primitive this project has
 * compiled against Spatial SDK 6.3.4 (app/PICO_SDK_NOTES.md).
 */
enum class PrimitiveShape { CYLINDER }

/** Colour family of a component that has not been visited yet. */
enum class Tint { NEUTRAL, ROOF }

data class PrimitiveSpec(val shape: PrimitiveShape, val tint: Tint)

/** The one place where a manifest anchor kind becomes a primitive. */
object PrimitiveCatalog {
    val DEFAULT = PrimitiveSpec(PrimitiveShape.CYLINDER, Tint.NEUTRAL)

    private val byKind = mapOf(
        "floor" to DEFAULT,
        "roof" to PrimitiveSpec(PrimitiveShape.CYLINDER, Tint.ROOF),
        "door" to DEFAULT,
        "room" to DEFAULT,
    )

    /** Unknown kinds get [DEFAULT]; this never fails. */
    fun forKind(kind: String): PrimitiveSpec = byKind[kind] ?: DEFAULT
}

/**
 * A cylinder filling a box [x, y, z]: diameter x, height y, then stretched along z by [depthScale].
 * Boxes with x == z stay circular; a door (z much smaller than x) becomes a thin slab-like shape.
 */
data class CylinderDimensions(val height: Double, val radius: Double, val depthScale: Double) {
    companion object {
        fun of(size: Vec3) = CylinderDimensions(height = size.y, radius = size.x / 2, depthScale = size.z / size.x)
    }
}
