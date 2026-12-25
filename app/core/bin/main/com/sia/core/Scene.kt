package com.sia.core

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Scene DSL v0 (docs/architecture/scene-dsl.md, schema/scene.schema.json). */
@Serializable
data class Scene(
    @SerialName("dsl_version") val dslVersion: String,
    val template: String,
    val concept: String,
    val stations: List<Station>,
    val tour: Tour,
)

@Serializable
data class Station(
    val anchor: String,
    val label: String,
    val say: String,
    val prop: String? = null,
)

@Serializable
data class Tour(val seconds: Int, val path: String)

/** Service -> client response envelope. */
@Serializable
data class SceneEnvelope(
    val scene: Scene,
    val assets: Map<String, String> = emptyMap(),
    val source: String,
    @SerialName("trace_id") val traceId: String,
)
