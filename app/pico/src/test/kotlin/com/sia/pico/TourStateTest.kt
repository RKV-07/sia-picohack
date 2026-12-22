package com.sia.pico

import com.sia.core.Scene
import com.sia.core.Station
import com.sia.core.Tour
import com.sia.pico.scene.TourState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TourStateTest {
    private val scene = Scene(
        "0", "stack_tower", "Recursion: fact(4)",
        listOf("floor_1", "floor_2", "floor_3", "roof").mapIndexed { i, a -> Station(a, "label $i", "say $i") },
        Tour(30, "ascend_then_descend"),
    )

    @Test fun nextUpdatesIndexAndCaptionAndStopsAtTheEnd() {
        val t = TourState(scene)
        assertEquals("label 0", t.caption.label)
        repeat(3) { assertTrue(t.hasNext); t.next() }
        assertEquals("label 3", t.caption.label); assertEquals("say 3", t.caption.say)
        assertFalse(t.hasNext)
        t.next()
        assertEquals(3, t.index)
    }

    @Test fun previousAndRestartReturnToTheStart() {
        val t = TourState(scene)
        t.previous(); assertEquals(0, t.index)
        t.next(); t.next(); t.previous(); assertEquals(1, t.index)
        t.restart(); assertEquals(0, t.index); assertEquals("label 0", t.caption.label)
    }
}
