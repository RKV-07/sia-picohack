package com.sia.core

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertTrue

class GenerationClientTest {
    private val sceneJson =
        checkNotNull(javaClass.classLoader.getResource("stack_tower.recursion_fact4.json")).readText()
    private val manifest = SceneLoader.parseManifest(
        checkNotNull(javaClass.classLoader.getResource("stack_tower.manifest.json")).readText()
    )

    private fun envelope(source: String = "generated") =
        """{"scene": $sceneJson, "assets": {"audio:0": "/assets/a.mp3"}, "source": "$source", "trace_id": "abc"}"""

    private fun withServer(status: Int, body: String, block: (String) -> Unit) {
        val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.createContext("/scenes") { exchange ->
            exchange.requestBody.bufferedReader(Charsets.UTF_8).use { it.readText() }
            val bytes = body.toByteArray(Charsets.UTF_8)
            exchange.sendResponseHeaders(status, bytes.size.toLong())
            exchange.responseBody.use { it.write(bytes) }
        }
        server.start()
        try {
            block("http://127.0.0.1:${server.address.port}")
        } finally {
            server.stop(0)
        }
    }

    private fun client(baseUrl: String) = HttpGenerationClient(baseUrl, { manifest })

    @Test fun postsPromptAndParsesEnvelope() {
        var result: GenerationResult? = null
        var baseUrl = ""
        withServer(200, envelope()) { url ->
            baseUrl = url
            result = client(url).generate("how does recursion work")
        }
        val ok = assertIs<GenerationResult.Success>(result)
        assertEquals("generated", ok.envelope.source)
        assertEquals("abc", ok.envelope.traceId)
        assertEquals("$baseUrl/assets/a.mp3", ok.envelope.assets["audio:0"])
        assertEquals("stack_tower", ok.manifest.id)
        assertEquals(4, ok.envelope.scene.stations.size)
    }

    @Test fun absoluteAssetUrlsAreKeptAsIs() {
        val absolute = envelope().replace("/assets/a.mp3", "https://cdn.test/a.mp3")
        var result: GenerationResult? = null
        withServer(200, absolute) { url -> result = client(url).generate("x") }
        val ok = assertIs<GenerationResult.Success>(result)
        assertEquals("https://cdn.test/a.mp3", ok.envelope.assets["audio:0"])
    }

    @Test fun requestBodyCarriesThePrompt() {
        val captured = StringBuilder()
        val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.createContext("/scenes") { exchange ->
            captured.append(exchange.requestBody.bufferedReader(Charsets.UTF_8).use { it.readText() })
            val bytes = envelope().toByteArray(Charsets.UTF_8)
            exchange.sendResponseHeaders(200, bytes.size.toLong())
            exchange.responseBody.use { it.write(bytes) }
        }
        server.start()
        try {
            val url = "http://127.0.0.1:${server.address.port}"
            assertIs<GenerationResult.Success>(client(url).generate("how does binary search work"))
        } finally {
            server.stop(0)
        }
        assertTrue(captured.contains("{\"prompt\":\"how does binary search work\"}"))
    }

    @Test fun non200ReturnsFailureWithStatus() {
        var result: GenerationResult? = null
        withServer(500, """{"error":"scene_unavailable"}""") { url ->
            result = client(url).generate("x")
        }
        val failure = assertIs<GenerationResult.Failure>(result)
        assertTrue(failure.message.contains("500"))
    }

    @Test fun invalidEnvelopeReturnsFailure() {
        var result: GenerationResult? = null
        withServer(200, "not json") { url -> result = client(url).generate("x") }
        assertIs<GenerationResult.Failure>(result)
    }

    @Test fun unknownTemplateReturnsFailure() {
        val bad = """{"scene": ${sceneJson.replace("\"stack_tower\"", "\"nope\"")}, "assets": {}, "source": "generated", "trace_id": "t"}"""
        var result: GenerationResult? = null
        withServer(200, bad) { url -> result = client(url).generate("x") }
        assertIs<GenerationResult.Failure>(result)
    }

    @Test fun unreachableServiceReturnsFailure() {
        // port 1 is closed on localhost
        val result = client("http://127.0.0.1:1").generate("x")
        assertIs<GenerationResult.Failure>(result)
    }
}
