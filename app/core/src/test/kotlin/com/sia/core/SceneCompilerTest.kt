package com.sia.core

import java.io.FileNotFoundException
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertTrue

class SceneCompilerTest {
    private fun res(name: String) =
        checkNotNull(javaClass.classLoader.getResource(name)) { "missing $name" }.readText()

    private fun loaded(name: String) = assertIs<SceneBundle.Result.Loaded>(SceneBundle.load(::res, name))
    private fun layout(name: String) = loaded(name).let { SceneLayout.build(it.scene, it.manifest) }

    private val stack = "stack_tower.recursion_fact4"
    private val hall = "halving_hall.binary_search_23"
    private val rooms = "room_network.bfs_rooms"

    private fun near(expected: Double, actual: Double) =
        assertTrue(abs(expected - actual) < 1e-9, "expected $expected, got $actual")

    private fun component(position: List<Double>, size: List<Double>, kind: String = "floor") =
        SceneComponent("a", kind, position, size, null)

    // --- every bundled template goes through the same compiler -----------------------------------
    @Test fun allThreeFixturesCompileAndFitTheView() {
        for (name in listOf(stack, hall, rooms)) {
            val components = layout(name)
            val fitted = SceneFit.fit(components)
            assertEquals(components.size, fitted.components.size, name)
            val view = SceneFit.DEFAULT_VIEW
            for (p in fitted.components) {
                assertTrue((abs(p.position.x) + p.size.x / 2) * fitted.scale <= view.width / 2 + 1e-9, name)
                assertTrue((abs(p.position.y) + p.size.y / 2) * fitted.scale <= view.height / 2 + 1e-9, name)
                assertTrue((abs(p.position.z) + p.size.z / 2) * fitted.scale <= view.depth / 2 + 1e-9, name)
            }
        }
    }

    @Test fun viewLeavesTheCaptionPanelFree() {
        val dpPerUnit = 840 / 0.56 // measured in the emulator, see SceneFit.DEFAULT_VIEW
        assertTrue(SceneFit.DEFAULT_VIEW.width * dpPerUnit <= 1080 - 2 * 32 - 32 - 440)
        assertTrue(SceneFit.DEFAULT_VIEW.height * dpPerUnit <= 640 - 2 * 32)
    }

    @Test fun manifestWithANonTowerShapeCompiles() {
        val manifest = SceneLoader.parseManifest(
            """{"id":"bridge","anchors":["left","right"],"required_anchors":["left"],"tour_paths":["walk"],
            "max_stations":2,"anchor_definitions":{
            "left":{"order":1,"kind":"pylon","position":[-3,1,0],"size":[1,2,1]},
            "right":{"order":2,"kind":"pylon","position":[3,1,0],"size":[1,2,1]}}}""",
        )
        val scene = Scene("0", "bridge", "Bridge", listOf(Station("left", "l", "s")), Tour(30, "walk"))
        val fitted = SceneFit.fit(SceneLayout.build(SceneLoader.check(scene, manifest), manifest))
        assertEquals(listOf(-3.0, 3.0), fitted.components.map { it.position.x })
        near(SceneFit.DEFAULT_VIEW.width / 7.0, fitted.scale)
    }

    // --- primitives ------------------------------------------------------------------------------
    @Test fun knownKindsKeepTheirLookAndUnknownKindsFallBack() {
        assertEquals(Tint.ROOF, PrimitiveCatalog.forKind("roof").tint)
        for (kind in listOf("floor", "door", "room", "no_such_kind", "")) {
            assertEquals(PrimitiveCatalog.DEFAULT, PrimitiveCatalog.forKind(kind), kind)
        }
    }

    @Test fun cylinderFillsTheBoxIncludingDepth() {
        val door = CylinderDimensions.of(Vec3(1.2, 2.2, 0.2))
        near(2.2, door.height)
        near(0.6, door.radius)
        near(0.2, door.radius * 2 * door.depthScale)
        near(1.0, CylinderDimensions.of(Vec3(0.6, 0.35, 0.6)).depthScale)
    }

    // --- bounds, centring, scale -----------------------------------------------------------------
    @Test fun boundsAndCentreUseAllThreeDimensions() {
        val b = SceneBounds.of(layout(hall))!!
        near(-1.0, b.min.x); near(1.0, b.max.x)
        near(-0.05, b.min.y); near(2.2, b.max.y)
        near(-0.5, b.min.z); near(16.1, b.max.z) // last door at z = 16 is 0.2 deep
        near(0.0, b.center.x); near(1.075, b.center.y); near(7.8, b.center.z)
    }

    @Test fun stackTowerFillsTheViewHeightAndKeepsItsOrientation() {
        val components = layout(stack)
        val fitted = SceneFit.fit(components)
        near(SceneFit.DEFAULT_VIEW.height / SceneBounds.of(components)!!.size.y, fitted.scale)
        assertEquals(false, fitted.quarterTurn)
        fitted.components.forEach { p ->
            near(p.component.position[1] - 0.9375, p.position.y)
            assertEquals(p.component.size, listOf(p.size.x, p.size.y, p.size.z))
        }
    }

    @Test fun depthIsCentredWhenTheSceneIsNotTurned() {
        val fitted = SceneFit.fit(layout(rooms))
        assertEquals(false, fitted.quarterTurn)
        val z = fitted.components.associate { it.component.anchor to it.position.z }
        near(1.6, z.getValue("start_room"))
        near(-1.6, z.getValue("room_f"))
    }

    @Test fun halvingHallDoorsStayApartAcrossTheScreen() {
        val fitted = SceneFit.fit(layout(hall))
        assertTrue(fitted.quarterTurn)
        val doors = fitted.components.filter { it.component.kind == "door" }
        assertEquals((1..8).map { "door_$it" }, doors.map { it.component.anchor })
        // Entrance side on the left, and a gap between each pair as seen from the front (x).
        doors.zipWithNext { a, b -> assertTrue(a.position.x + a.size.x / 2 < b.position.x - b.size.x / 2) }
        // The wide side faces the viewer.
        doors.forEach { near(1.2, it.size.x); near(0.2, it.size.z) }
    }

    /** Share of [part] that is behind [front], seen from the front (+z). */
    private fun hidden(part: PlacedComponent, front: PlacedComponent): Double {
        if (front.position.z <= part.position.z) return 0.0
        fun overlap(p: Double, sp: Double, q: Double, sq: Double) =
            (minOf(p + sp / 2, q + sq / 2) - maxOf(p - sp / 2, q - sq / 2)).coerceAtLeast(0.0)
        return overlap(part.position.x, part.size.x, front.position.x, front.size.x) *
            overlap(part.position.y, part.size.y, front.position.y, front.size.y) / (part.size.x * part.size.y)
    }

    @Test fun noPartOfAnyFixtureIsMostlyHidden() {
        for (name in listOf(stack, hall, rooms)) {
            val parts = SceneFit.fit(layout(name)).components
            for (part in parts) for (front in parts) {
                assertTrue(hidden(part, front) <= 0.5, "$name: ${part.component.anchor} is behind ${front.component.anchor}")
            }
        }
    }

    @Test fun theLastRoomIsRaisedClearOfTheRoomInFront() {
        val parts = SceneFit.fit(layout(rooms)).components.associateBy { it.component.anchor }
        near(0.0, hidden(parts.getValue("room_f"), parts.getValue("room_c")))
        assertTrue(parts.getValue("room_f").position.y > parts.getValue("room_c").position.y)
    }

    @Test fun aCorridorWhosePartsWouldTouchIsTurnedAsAWhole() {
        val fitted = SceneFit.fit((0..5).map { component(listOf(0.0, 0.0, it.toDouble()), listOf(2.0, 1.0, 0.5)) })
        assertTrue(fitted.quarterTurn)
        fitted.components.forEach { near(0.5, it.size.x); near(2.0, it.size.z) }
        fitted.components.zipWithNext { a, b -> assertTrue(a.position.x + a.size.x / 2 < b.position.x - b.size.x / 2) }
    }

    @Test fun highlightedDoorsAreRepresented() {
        val components = layout(hall).associateBy { it.anchor }
        assertEquals(VisualState.CURRENT, components.getValue("door_4").stateAt(1))
        assertEquals(VisualState.UPCOMING, components.getValue("door_6").stateAt(1))
        assertEquals(VisualState.VISITED, components.getValue("door_4").stateAt(2))
        assertEquals(VisualState.CURRENT, components.getValue("door_6").stateAt(2))
        assertEquals(VisualState.UNUSED, components.getValue("door_5").stateAt(2))
    }

    @Test fun emptyInvalidAndDegenerateBoundsDoNotCrash() {
        assertEquals(null, SceneBounds.of(emptyList()))
        assertTrue(SceneFit.fit(emptyList()).components.isEmpty())
        val invalid = listOf(
            component(listOf(0.0), listOf(1.0, 1.0, 1.0)),
            component(listOf(0.0, 0.0, 0.0), listOf(0.0, 1.0, 1.0)),
            component(listOf(Double.NaN, 0.0, 0.0), listOf(1.0, 1.0, 1.0)),
            component(listOf(0.0, 0.0, 0.0), listOf(1.0, Double.POSITIVE_INFINITY, 1.0)),
        )
        assertTrue(SceneFit.fit(invalid).components.isEmpty())
        near(SceneFit.MAX_SCALE, SceneFit.scaleFor(Vec3(0.0, 0.0, 0.0)))
        near(SceneFit.DEFAULT_VIEW.height / 10.0, SceneFit.scaleFor(Vec3(0.0, 10.0, 0.0)))
        val valid = component(listOf(5.0, 5.0, 5.0), listOf(1.0, 1.0, 1.0))
        assertEquals(Vec3(0.0, 0.0, 0.0), SceneFit.fit(invalid + valid).components.single().position)
    }

    // --- bundle ----------------------------------------------------------------------------------
    @Test fun listsFixturesSortedAndSurvivesAListingError() {
        val names = SceneBundle.list { dir ->
            assertEquals("fixtures", dir)
            listOf("b.json", "notes.txt", "a.json")
        }
        assertEquals(listOf("a.json", "b.json"), names)
        assertTrue(SceneBundle.list { throw java.io.IOException("boom") }.isEmpty())
    }

    @Test fun loadsByNameWithOrWithoutExtensionFromTheAssetLayout() {
        val assets = mapOf(
            "fixtures/$hall.json" to res("$hall.json"),
            "templates/halving_hall.manifest.json" to res("halving_hall.manifest.json"),
        )
        val read = { n: String -> assets[SceneBundle.assetPath(n)] ?: throw FileNotFoundException(n) }
        for (name in listOf(hall, "$hall.json")) {
            assertEquals("halving_hall", assertIs<SceneBundle.Result.Loaded>(SceneBundle.load(read, name)).manifest.id)
        }
    }

    @Test fun everyFixtureInTheRepositoryLoads() {
        // Gradle runs tests in app/core, so this is the repository's fixtures/ directory.
        val names = SceneBundle.list { java.io.File("../../fixtures").list()?.toList().orEmpty() }
        assertTrue(names.size >= 3, "found only $names")
        names.forEach { loaded(it) }
    }

    @Test fun missingAndUnsafeNamesGiveMeaningfulErrors() {
        val read = { n: String -> throw FileNotFoundException(n) }
        val missing = assertIs<SceneBundle.Result.Failed>(SceneBundle.load(read, "nope"))
        assertEquals("No bundled scene named 'nope'", missing.message)
        for (bad in listOf("", "../x", "a/b")) {
            val failed = assertIs<SceneBundle.Result.Failed>(SceneBundle.load({ error("must not read") }, bad))
            assertTrue(failed.message.startsWith("Invalid scene name"))
        }
        val noManifest = assertIs<SceneBundle.Result.Failed>(
            SceneBundle.load({ if (it.endsWith(".manifest.json")) throw FileNotFoundException(it) else res(it) }, hall),
        )
        assertTrue("halving_hall" in noManifest.message)
    }
}
