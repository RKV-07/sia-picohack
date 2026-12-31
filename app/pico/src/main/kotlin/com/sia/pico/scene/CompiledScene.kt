package com.sia.pico.scene

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.BlendingMode
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector3
import com.sia.core.CylinderDimensions
import com.sia.core.PrimitiveCatalog
import com.sia.core.PrimitiveShape
import com.sia.core.SceneComponent
import com.sia.core.SceneFit
import com.sia.core.Tint
import com.sia.core.VisualState
import com.sia.core.stateAt

/**
 * Entities for any template: one primitive per manifest anchor, placed by [SceneFit] and shaped by
 * [PrimitiveCatalog]. Owns every mesh/material/entity it creates; call [close] to release them.
 */
class CompiledScene(private val components: List<SceneComponent>) : AutoCloseable {
    private class Part(val component: SceneComponent, val material: UnlitMaterial)

    private var root: Entity? = null
    private val meshes = mutableListOf<MeshResource>()
    private val parts = mutableListOf<Part>()

    fun create(): Entity {
        check(root == null) { "Scene already created" }
        val fitted = SceneFit.fit(components)
        val sceneRoot = Entity().apply { setName("scene") }
        fitted.components.forEach { placed ->
            val c = placed.component
            val dimensions = CylinderDimensions.of(placed.size)
            val mesh = when (PrimitiveCatalog.forKind(c.kind).shape) {
                PrimitiveShape.CYLINDER ->
                    MeshResource.createCylinder(dimensions.height.toFloat(), dimensions.radius.toFloat())
            }
            meshes += mesh
            val material = UnlitMaterial.create(BlendingMode.OPAQUE)
                .apply { setBaseColor(color(c, VisualState.UPCOMING)) }
            val entity = ModelEntity(mesh, material).apply {
                setName(c.anchor)
                components[TransformComponent::class.java]?.setPosition(
                    Vector3(placed.position.x.toFloat(), placed.position.y.toFloat(), placed.position.z.toFloat())
                )
                components[TransformComponent::class.java]?.setScaleVector(
                    Vector3(1f, 1f, dimensions.depthScale.toFloat())
                )
            }
            sceneRoot.addChild(entity)
            parts += Part(c, material)
        }
        sceneRoot.components[TransformComponent::class.java]?.setScaleVector(Vector3(fitted.scale.toFloat()))
        root = sceneRoot
        return sceneRoot
    }

    /** Highlights the current station's component, marks visited ones, dims unused geometry. */
    fun render(currentStation: Int) {
        parts.forEach { p -> p.material.setBaseColor(color(p.component, p.component.stateAt(currentStation))) }
    }

    override fun close() {
        root?.destroy()
        root = null
        parts.forEach { it.material.close() }
        parts.clear()
        meshes.forEach { it.close() }
        meshes.clear()
    }

    private fun color(c: SceneComponent, s: VisualState): Color4 = when (s) {
        VisualState.CURRENT -> Color4(1.0f, 0.75f, 0.10f, 1f) // amber
        VisualState.VISITED -> Color4(0.20f, 0.55f, 1.0f, 1f) // blue
        VisualState.UPCOMING -> when (PrimitiveCatalog.forKind(c.kind).tint) {
            Tint.ROOF -> Color4(0.85f, 0.35f, 0.35f, 1f)
            Tint.NEUTRAL -> Color4(0.75f, 0.75f, 0.80f, 1f)
        }
        VisualState.UNUSED -> Color4(0.28f, 0.28f, 0.32f, 1f) // dark: geometry no station uses
    }
}
