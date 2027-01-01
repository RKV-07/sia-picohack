package com.sia.core

import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json

class SceneFormatException(message: String, cause: Throwable? = null) : Exception(message, cause)

/**
 * Parses and re-checks scenes on the client (the service is the authoritative validator; these
 * checks mirror schema/scene.schema.json + the template manifest). Takes JSON text so it stays free
 * of Android types; the app reads the bundled asset and passes it in.
 */
object SceneLoader {
    private val strict = Json { ignoreUnknownKeys = false }
    private val lenient = Json { ignoreUnknownKeys = true }

    // Unicode whitespace, matching the schema's regex semantics (e.g. no-break space splits words).
    // Spelled out because Android's regex engine rejects the JVM-only (?U) flag and crashes the app.
    internal val whitespace = Regex("[\\s\\u0085\\p{Z}]+")
    private val anchorPattern = Regex("^[a-z][a-z0-9_]*$")
    private val propPattern = Regex("^(tripo|lib):[A-Za-z0-9_-]+$")
    private val sources = setOf("generated", "repaired", "fallback")

    private fun fail(msg: String): Nothing = throw SceneFormatException(msg)

    private fun String.stripBom() = removePrefix("\uFEFF")

    fun parseManifest(json: String): TemplateManifest =
        checkManifest(decode(lenient, json.stripBom()))

    /** Decodes without checks; used to learn which template manifest to load. */
    fun parseSceneUnchecked(json: String): Scene = decode(strict, json.stripBom())

    fun parseScene(json: String, manifest: TemplateManifest): Scene =
        check(parseSceneUnchecked(json), manifest)

    fun parseEnvelope(json: String, manifest: TemplateManifest): SceneEnvelope {
        val env = decode<SceneEnvelope>(strict, json.stripBom())
        if (env.source !in sources) fail("Unknown source ${env.source}")
        if (env.traceId.isBlank()) fail("Blank trace_id")
        check(env.scene, manifest)
        return env
    }

    private inline fun <reified T> decode(format: Json, text: String): T =
        try {
            format.decodeFromString<T>(text)
        } catch (e: SerializationException) {
            throw SceneFormatException("Malformed JSON: ${e.message}", e)
        } catch (e: IllegalArgumentException) {
            throw SceneFormatException("Malformed JSON: ${e.message}", e)
        }

    /** Manifest self-consistency, so layout code can rely on it. */
    fun checkManifest(m: TemplateManifest): TemplateManifest {
        if (m.anchors.isEmpty() || m.anchors.toSet().size != m.anchors.size) fail("Manifest anchors empty or duplicated")
        if (m.maxStations !in 1..m.anchors.size) fail("Manifest max_stations out of range")
        m.requiredAnchors.firstOrNull { it !in m.anchors }?.let { fail("Manifest required anchor $it is not an anchor") }
        if (m.tourPaths.isEmpty()) fail("Manifest has no tour_paths")
        if (m.anchorDefinitions.keys != m.anchors.toSet()) fail("anchor_definitions must cover exactly the anchors")
        if (m.anchorDefinitions.values.map { it.order }.toSet().size != m.anchors.size) fail("Duplicate anchor order")
        m.anchorDefinitions.forEach { (a, d) ->
            if (d.position.size != 3 || d.size.size != 3) fail("Anchor $a needs 3-component position and size")
            if ((d.position + d.size).any { !it.isFinite() }) fail("Anchor $a has a non-finite number")
            if (d.size.any { it <= 0.0 }) fail("Anchor $a has non-positive size")
        }
        return m
    }

    fun check(scene: Scene, manifest: TemplateManifest): Scene {
        if (scene.dslVersion.substringBefore('.') != "0") fail("Unsupported dsl_version ${scene.dslVersion}")
        if (scene.template != manifest.id) fail("Template ${scene.template} != manifest ${manifest.id}")
        if (scene.concept.isBlank()) fail("Blank concept")
        if (scene.stations.isEmpty() || scene.stations.size > manifest.maxStations)
            fail("Need 1..${manifest.maxStations} stations, got ${scene.stations.size}")
        if (scene.tour.seconds != 30) fail("tour.seconds must be 30")
        if (scene.tour.path !in manifest.tourPaths) fail("Unknown tour.path ${scene.tour.path}")

        val anchors = scene.stations.map { it.anchor }
        if (anchors.toSet().size != anchors.size) fail("Duplicate anchors")
        anchors.firstOrNull { !anchorPattern.matches(it) || it !in manifest.anchors }
            ?.let { fail("Unknown anchor $it") }
        manifest.requiredAnchors.firstOrNull { it !in anchors }?.let { fail("Missing required anchor $it") }

        scene.stations.forEach {
            // JSON Schema maxLength counts code points, not UTF-16 units.
            if (it.label.isBlank() || it.label.codePointCount(0, it.label.length) > 40)
                fail("Bad label length for ${it.anchor}")
            if (it.say.isBlank() || '`' in it.say || it.say.trim().split(whitespace).size > 25)
                fail("Bad say for ${it.anchor}")
            if (it.prop != null && !propPattern.matches(it.prop)) fail("Bad prop for ${it.anchor}")
        }
        return scene
    }
}
