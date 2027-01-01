package com.sia.core

import java.io.File
import java.io.FileNotFoundException
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertIs
import kotlin.test.assertTrue

class EdgeCaseTest {
    private fun res(name: String) =
        checkNotNull(javaClass.classLoader.getResource(name)) { "missing $name" }.readText()

    private val manifest = SceneLoader.parseManifest(res("stack_tower.manifest.json"))
    private val scene = SceneLoader.parseScene(res("stack_tower.recursion_fact4.json"), manifest)

    private fun rejects(s: Scene) = assertFailsWith<SceneFormatException> { SceneLoader.check(s, manifest) }
    private fun withStation(i: Int, f: (Station) -> Station) =
        scene.copy(stations = scene.stations.mapIndexed { n, s -> if (n == i) f(s) else s })

    // --- boundaries mirrored from schema/scene.schema.json -------------------------------------
    @Test fun labelLimitCountsCodePointsNotUtf16Units() {
        val emoji40 = "\uD83D\uDE00".repeat(40) // 40 code points, 80 UTF-16 units
        SceneLoader.check(withStation(0) { it.copy(label = emoji40) }, manifest)
        rejects(withStation(0) { it.copy(label = "x".repeat(41)) })
        rejects(withStation(0) { it.copy(label = "   ") })
    }

    @Test fun sayLimitIs25WordsAndUnicodeWhitespaceSeparatesWords() {
        SceneLoader.check(withStation(0) { it.copy(say = List(25) { "w" }.joinToString(" ")) }, manifest)
        rejects(withStation(0) { it.copy(say = List(26) { "w" }.joinToString(" ")) })
        rejects(withStation(0) { it.copy(say = List(26) { "w" }.joinToString("\u00A0")) }) // no-break space
        rejects(withStation(0) { it.copy(say = "  ") })
        rejects(withStation(0) { it.copy(say = "use `code`") })
    }

    @Test fun whitespaceMatchesTheJvmUnicodeDefinition() {
        // The app must not use (?U) itself (Android rejects it), but the JVM can check the spelled-out set.
        val expected = Regex("(?U)\\s")
        (Char.MIN_VALUE..Char.MAX_VALUE).forEach { c ->
            assertEquals(expected.matches(c.toString()), SceneLoader.whitespace.matches(c.toString()), "U+%04X".format(c.code))
        }
    }

    @Test fun mainSourcesAvoidRegexFlagsAndroidRejects() {
        // JVM tests cannot run Android's regex engine, so look for the unsupported flag in the source.
        val banned = Regex("""\(\?[a-zA-Z]*U[a-zA-Z]*[):-]|UNICODE_CHARACTER_CLASS""")
        val files = listOf("src/main", "../pico/src/main").flatMap { dir ->
            File(dir).walkTopDown().filter { it.extension == "kt" }.toList()
        }
        assertTrue(files.any { it.name == "SceneLoader.kt" } && files.any { it.name == "TourScreen.kt" }, "sources not found")
        val bad = files.flatMap { f ->
            f.readLines().filter { !it.trim().startsWith("//") && banned.containsMatchIn(it) }.map { "${f.name}: $it" }
        }
        assertEquals(emptyList(), bad)
    }

    @Test fun propPrefixIsEnforced() {
        SceneLoader.check(withStation(0) { it.copy(prop = "lib:brass_elevator") }, manifest)
        rejects(withStation(0) { it.copy(prop = "http:evil") })
    }

    @Test fun rejectsBlankConceptAndMajorVersionBump() {
        rejects(scene.copy(concept = " "))
        rejects(scene.copy(dslVersion = "1.0"))
        SceneLoader.check(scene.copy(dslVersion = "0.1"), manifest) // same major is accepted (docs)
    }

    @Test fun rejectsDuplicateUnknownAndOverlongStationLists() {
        rejects(withStation(1) { it.copy(anchor = "floor_1") })
        rejects(withStation(1) { it.copy(anchor = "Floor_2") })
        rejects(scene.copy(stations = List(7) { scene.stations[0] }))
        rejects(scene.copy(stations = emptyList()))
    }

    // --- input robustness ------------------------------------------------------------------------
    @Test fun toleratesUtf8Bom() {
        SceneLoader.parseScene("\uFEFF" + res("stack_tower.recursion_fact4.json"), manifest)
        SceneLoader.parseManifest("\uFEFF" + res("stack_tower.manifest.json"))
    }

    @Test fun envelopeRejectsUnknownSourceAndBlankTrace() {
        val s = res("stack_tower.recursion_fact4.json")
        fun env(source: String, trace: String) =
            """{"scene": $s, "assets": {}, "source": "$source", "trace_id": "$trace"}"""
        SceneLoader.parseEnvelope(env("generated", "t"), manifest)
        assertFailsWith<SceneFormatException> { SceneLoader.parseEnvelope(env("magic", "t"), manifest) }
        assertFailsWith<SceneFormatException> { SceneLoader.parseEnvelope(env("fallback", " "), manifest) }
    }

    @Test fun manifestSelfConsistencyIsChecked() {
        val bad = manifest.copy(anchorDefinitions = manifest.anchorDefinitions - "floor_5")
        assertFailsWith<SceneFormatException> { SceneLoader.checkManifest(bad) }
        assertFailsWith<SceneFormatException> {
            SceneLoader.checkManifest(manifest.copy(requiredAnchors = listOf("attic")))
        }
        assertFailsWith<SceneFormatException> {
            val d = manifest.anchorDefinitions.getValue("roof")
            SceneLoader.checkManifest(
                manifest.copy(anchorDefinitions = manifest.anchorDefinitions + ("roof" to d.copy(size = listOf(1.0, 1.0))))
            )
        }
    }

    // --- asset bundle ------------------------------------------------------------------------------
    @Test fun bundleLoadsFixtureAndManifestThroughReader() {
        val r = SceneBundle.load({ res(it) }, "stack_tower.recursion_fact4")
        val loaded = assertIs<SceneBundle.Result.Loaded>(r)
        assertEquals(4, loaded.scene.stations.size)
        assertEquals("stack_tower", loaded.manifest.id)
    }

    @Test fun bundleReportsMissingAndCorruptAssetsInsteadOfThrowing() {
        assertIs<SceneBundle.Result.Failed>(SceneBundle.load({ throw FileNotFoundException(it) }, "stack_tower.recursion_fact4"))
        assertIs<SceneBundle.Result.Failed>(SceneBundle.load({ "not json" }, "stack_tower.recursion_fact4"))
        assertIs<SceneBundle.Result.Failed>(
            SceneBundle.load({ if (it.endsWith(".manifest.json")) throw FileNotFoundException(it) else res(it) }, "stack_tower.recursion_fact4")
        )
    }

    // --- navigation boundaries ------------------------------------------------------------------------
    @Test fun navigatorDoesNotMovePastEitherEnd() {
        val nav = StationNavigator(scene)
        assertFalse(nav.previous()); assertEquals(0, nav.index)
        repeat(10) { nav.next() }
        assertEquals(scene.stations.lastIndex, nav.index)
        assertTrue(nav.isLast); assertFalse(nav.next())
        assertEquals(scene.stations.size, nav.caption().total)
    }

    @Test fun singleStationSceneIsNavigable() {
        val one = StationNavigator(scene.copy(stations = listOf(scene.stations.last())))
        assertTrue(one.isLast); assertFalse(one.hasPrevious); assertFalse(one.next())
        assertEquals(1, one.caption().position)
    }

    @Test fun navigatorRejectsEmptyScene() {
        assertFailsWith<IllegalArgumentException> { StationNavigator(scene.copy(stations = emptyList())) }
    }
}
