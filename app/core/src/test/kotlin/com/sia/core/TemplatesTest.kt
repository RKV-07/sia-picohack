package com.sia.core

import java.net.InetAddress
import java.net.ServerSocket
import kotlin.concurrent.thread
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertIs

/** Every template loads in the app, and the app copes with bad tours and a silent service (issue #26). */
class TemplatesTest {
    private fun res(name: String) =
        checkNotNull(javaClass.classLoader.getResource(name)) { "missing $name" }.readText()

    private fun assertLoads(sceneAsset: String, anchors: List<String>) {
        val loaded = assertIs<SceneBundle.Result.Loaded>(SceneBundle.load({ res(it) }, sceneAsset))
        val layout = TowerLayout.build(loaded.scene, loaded.manifest)
        assertEquals(loaded.manifest.anchors.size, layout.size)
        val visited = layout.filter { it.stationIndex != null }.sortedBy { it.stationIndex }
        assertEquals(anchors, visited.map { it.anchor })
        assertEquals(anchors.indices.toList(), visited.map { it.stationIndex })
    }

    @Test fun stackTowerLoads() =
        assertLoads("stack_tower.recursion_fact4.json", listOf("floor_1", "floor_2", "floor_3", "roof"))

    @Test fun halvingHallLoads() =
        assertLoads("halving_hall.binary_search_23.json", listOf("entrance", "door_4", "door_6", "door_7"))

    @Test fun roomNetworkLoads() = assertLoads(
        "room_network.bfs_rooms.json",
        listOf("start_room", "room_b", "room_c", "room_d", "room_e", "room_f"),
    )

    @Test fun rejectsAWrongTour() {
        val manifest = SceneLoader.parseManifest(res("stack_tower.manifest.json"))
        val scene = SceneLoader.parseScene(res("stack_tower.recursion_fact4.json"), manifest)
        assertFailsWith<SceneFormatException> {
            SceneLoader.check(scene.copy(tour = Tour(30, "walk_halving")), manifest)
        }
        assertFailsWith<SceneFormatException> {
            SceneLoader.check(scene.copy(tour = Tour(31, "ascend_then_descend")), manifest)
        }
    }

    @Test fun givesUpOnAServiceThatNeverAnswers() {
        ServerSocket(0, 1, InetAddress.getByName("127.0.0.1")).use { server ->
            val client = HttpGenerationClient(
                "http://127.0.0.1:${server.localPort}",
                { SceneLoader.parseManifest(res("stack_tower.manifest.json")) },
                connectTimeoutMs = 300,
                readTimeoutMs = 300,
            )
            var result: GenerationResult? = null
            val call = thread(isDaemon = true) { result = client.generate("recursion") }
            call.join(5_000)
            assertFalse(call.isAlive, "the call is still waiting")
            assertIs<GenerationResult.Failure>(result)
        }
    }
}
