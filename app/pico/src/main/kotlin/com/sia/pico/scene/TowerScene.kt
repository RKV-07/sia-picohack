package com.sia.pico.scene

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.BlendingMode
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import com.sia.core.TowerComponent

/**
 * Stack Tower built from primitive cylinders, one per manifest anchor (positions/sizes come from
 * schema/templates/stack_tower.manifest.json via [com.sia.core.TowerLayout]).
 *
 * Owns every mesh/material/entity it creates; call [close] to release them.
 */
class TowerScene(private val layout: List<TowerComponent>) : AutoCloseable {
    private class Part(val component: TowerComponent, val entity: ModelEntity, val material: UnlitMaterial)

    private var root: Entity? = null
    private val meshes = mutableListOf<MeshResource>()
    private val parts = mutableListOf<Part>()

    fun create(): Entity {
        check(root == null) { "Tower already created" }
        val tower = Entity().apply { setName("stack_tower") }
        layout.forEach { c ->
            // Manifest size is a box [x, y, z] in metres; a cylinder uses height = y, radius = x / 2.
            val mesh = MeshResource.createCylinder(c.size[1].toFloat(), (c.size[0] / 2.0).toFloat())
            meshes += mesh
            val material = UnlitMaterial.create(BlendingMode.OPAQUE).apply { setBaseColor(color(c, State.UPCOMING)) }
            val entity = ModelEntity(mesh, material).apply {
                setName(c.anchor)
                components[TransformComponent::class.java]?.setPosition(
                    Vector3(c.position[0].toFloat(), (c.position[1] - CENTER_Y).toFloat(), c.position[2].toFloat())
                )
            }
            tower.addChild(entity)
            parts += Part(c, entity, material)
        }
        tower.components[TransformComponent::class.java]?.setScaleVector(Vector3(WORLD_SCALE))
        root = tower
        return tower
    }

    /** Highlights the current station's component, marks visited ones, dims unused geometry. */
    fun render(currentStation: Int) {
        parts.forEach { p ->
            val idx = p.component.stationIndex
            val state = when {
                idx == null -> State.UNUSED
                idx == currentStation -> State.CURRENT
                idx < currentStation -> State.VISITED
                else -> State.UPCOMING
            }
            p.material.setBaseColor(color(p.component, state))
        }
    }

    override fun close() {
        root?.destroy()
        root = null
        parts.forEach { it.material.close() }
        parts.clear()
        meshes.forEach { it.close() }
        meshes.clear()
    }

    private enum class State { CURRENT, VISITED, UPCOMING, UNUSED }

    private fun color(c: TowerComponent, s: State): Color4 = when (s) {
        State.CURRENT -> Color4(1.0f, 0.75f, 0.10f, 1f)   // amber
        State.VISITED -> Color4(0.20f, 0.55f, 1.0f, 1f)   // blue
        State.UPCOMING -> if (c.kind == "roof") Color4(0.85f, 0.35f, 0.35f, 1f) else Color4(0.75f, 0.75f, 0.80f, 1f)
        State.UNUSED -> Color4(0.28f, 0.28f, 0.32f, 1f)   // dark: template geometry no station uses
    }

    companion object {
        /**
         * Tuning knobs, NOT verified on a device: content-space units inside SpatialView are not
         * documented in the samples I could read. Adjust in the emulator (see app/PICO_SDK_NOTES.md).
         */
        const val WORLD_SCALE = 0.25f
        /** Roughly half the tower height (manifest metres), so the tower is centred on the origin. */
        const val CENTER_Y = 1.0
    }
}
