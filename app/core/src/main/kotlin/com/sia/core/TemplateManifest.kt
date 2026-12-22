package com.sia.core

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** schema/templates/<id>.manifest.json. Unknown keys are ignored so manifests can grow. */
@Serializable
data class TemplateManifest(
    val id: String,
    val anchors: List<String>,
    @SerialName("required_anchors") val requiredAnchors: List<String>,
    @SerialName("tour_paths") val tourPaths: List<String>,
    @SerialName("max_stations") val maxStations: Int,
    @SerialName("anchor_definitions") val anchorDefinitions: Map<String, AnchorDefinition>,
)

@Serializable
data class AnchorDefinition(
    val order: Int,
    val kind: String,
    /** Centre of the component in tower-local metres, y up. */
    val position: List<Double>,
    val size: List<Double>,
)
