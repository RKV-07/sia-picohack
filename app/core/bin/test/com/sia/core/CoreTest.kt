package com.sia.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class CoreTest {
    private fun res(name: String) =
        checkNotNull(javaClass.classLoader.getResource(name)) { "missing $name" }.readText()

    private val manifest = SceneLoader.parseManifest(res("stack_tower.manifest.json"))
    private val scene = SceneLoader.parseScene(res("stack_tower.recursion_fact4.json"), manifest)

    @Test fun fixtureParsesWithFourStations() {
        assertEquals(4, scene.stations.size)
        assertEquals(listOf("floor_1", "floor_2", "floor_3", "roof"), scene.stations.map { it.anchor })
    }

    @Test fun envelopeParses() {
        val json = """{"scene": ${res("stack_tower.recursion_fact4.json")},
            "assets": {}, "source": "fallback", "trace_id": "abc"}"""
        val env = SceneLoader.parseEnvelope(json, manifest)
        assertEquals("fallback", env.source)
        assertEquals(4, env.scene.stations.size)
    }

    @Test fun rejectsUnknownFieldsAndBadScenes() {
        assertFailsWith<SceneFormatException> {
            SceneLoader.parseScene(res("stack_tower.recursion_fact4.json").replace("\"tour\"", "\"extra\": 1, \"tour\""), manifest)
        }
        assertFailsWith<SceneFormatException> { SceneLoader.parseScene("{}", manifest) }
        assertFailsWith<SceneFormatException> {
            SceneLoader.check(scene.copy(stations = scene.stations.dropLast(1)), manifest) // roof missing
        }
        assertFailsWith<SceneFormatException> {
            SceneLoader.check(scene.copy(dslVersion = "1"), manifest)
        }
    }

    @Test fun navigatorStepsThroughAllStationsAndUpdatesCaption() {
        val nav = StationNavigator(scene)
        val labels = mutableListOf(nav.caption().label)
        while (nav.next()) labels += nav.caption().label
        assertEquals(scene.stations.map { it.label }, labels)
        assertFalse(nav.next())
        assertEquals(4, nav.caption().position)
        assertEquals(scene.stations.last().say, nav.caption().say)
        assertTrue(nav.previous())
        nav.restart()
        assertEquals(0, nav.index)
    }

    @Test fun layoutMapsEachStationToItsAnchor() {
        val layout = TowerLayout.build(scene, manifest)
        assertEquals(manifest.anchors.size, layout.size)
        assertEquals(listOf(0, 1, 2, null, null, 3), layout.map { it.stationIndex })
        assertNull(layout.first { it.anchor == "floor_4" }.stationIndex)
    }
}
