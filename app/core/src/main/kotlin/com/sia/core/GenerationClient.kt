package com.sia.core

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Result of asking the generation service for a scene. Never throws. */
sealed interface GenerationResult {
    data class Success(val envelope: SceneEnvelope, val manifest: TemplateManifest) : GenerationResult
    data class Failure(val message: String) : GenerationResult
}

/** Anything that turns a prompt into a scene (HTTP in the app, fake in tests). */
interface SceneGenerator {
    /** Cancelling aborts the request; the returned result is then a failure to be ignored. */
    fun generate(prompt: String, cancellation: Cancellation = Cancellation()): GenerationResult
}

@Serializable
private data class SceneRequestBody(val prompt: String)

@Serializable
private data class ProbeScene(val template: String)

@Serializable
private data class TemplateProbe(val scene: ProbeScene)

/**
 * Tiny HTTP client for `POST /scenes` (docs/architecture/scene-dsl.md).
 *
 * Plain `HttpURLConnection` + `kotlinx.serialization`, so it lives in `:core` and is unit-testable
 * on the JVM. The caller supplies the manifest reader (Android reads app assets; tests pass fakes).
 */
class HttpGenerationClient(
    baseUrl: String,
    private val readManifest: (templateId: String) -> TemplateManifest,
    private val connectTimeoutMs: Int = 10_000,
    private val readTimeoutMs: Int = 90_000,
) : SceneGenerator {
    private val baseUrl = baseUrl.trimEnd('/')
    private val lenient = Json { ignoreUnknownKeys = true }
    private val strict = Json { ignoreUnknownKeys = false }

    override fun generate(prompt: String, cancellation: Cancellation): GenerationResult {
        return try {
            if (cancellation.isCancelled) return GenerationResult.Failure(CANCELLED)
            val requestBody = strict.encodeToString(SceneRequestBody.serializer(), SceneRequestBody(prompt))
                .toByteArray(Charsets.UTF_8)
            val connection = (URL("$baseUrl/scenes").openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = connectTimeoutMs
                readTimeout = readTimeoutMs
                doOutput = true
                // Streaming mode stops HttpURLConnection from silently re-sending an aborted POST.
                setFixedLengthStreamingMode(requestBody.size)
                setRequestProperty("Content-Type", "application/json")
                setRequestProperty("Accept", "application/json")
            }
            try {
                cancellation.onCancel { connection.disconnect() }
                connection.outputStream.use { it.write(requestBody) }
                if (cancellation.isCancelled) return GenerationResult.Failure(CANCELLED)
                val code = connection.responseCode
                val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                if (code !in 200..299) {
                    GenerationResult.Failure("Service returned HTTP $code${errorDetail(body)}")
                } else {
                    resolve(body)
                }
            } finally {
                connection.disconnect()
            }
        } catch (e: IOException) {
            GenerationResult.Failure("Cannot reach the generation service at $baseUrl (${e.message ?: "network error"})")
        } catch (e: Exception) {
            GenerationResult.Failure("Generation failed: ${e.message ?: e.javaClass.simpleName}")
        }
    }

    private fun resolve(body: String): GenerationResult = try {
        val template = lenient.decodeFromString(TemplateProbe.serializer(), body).scene.template
        val manifest = readManifest(template)
        val envelope = SceneLoader.parseEnvelope(body, manifest)
        GenerationResult.Success(envelope.copy(assets = absoluteAssets(envelope.assets)), manifest)
    } catch (e: SceneFormatException) {
        GenerationResult.Failure("Invalid scene from service: ${e.message}")
    } catch (e: Exception) {
        GenerationResult.Failure("Invalid scene from service: ${e.message ?: e.javaClass.simpleName}")
    }

    /**
     * Asset URLs may arrive relative (`/assets/<file>`) when the service has no
     * `SIA_PUBLIC_BASE_URL`; resolve them against the service origin so the app can fetch them.
     */
    private fun absoluteAssets(assets: Map<String, String>): Map<String, String> =
        assets.mapValues { (_, url) ->
            when {
                url.startsWith("http://") || url.startsWith("https://") -> url
                url.startsWith("/") -> "$baseUrl$url"
                else -> "$baseUrl/$url"
            }
        }

    private companion object {
        const val CANCELLED = "Generation cancelled"
    }

    private fun errorDetail(body: String): String {
        if (body.isBlank()) return ""
        val text = body.trim().take(200)
        return ": $text"
    }
}
