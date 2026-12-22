package com.sia.pico.scene

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.sia.core.Caption
import com.sia.core.Scene
import com.sia.core.StationNavigator

/** Compose-observable wrapper over the pure [StationNavigator]; all rules stay in :core. */
class TourState(scene: Scene) {
    private val navigator = StationNavigator(scene)

    var index by mutableIntStateOf(navigator.index)
        private set
    var caption by mutableStateOf(navigator.caption())
        private set

    val total: Int = navigator.size
    val hasNext: Boolean get() = index < total - 1
    val hasPrevious: Boolean get() = index > 0

    fun next() = update(navigator.next())
    fun previous() = update(navigator.previous())
    fun restart() { navigator.restart(); update(true) }

    private fun update(moved: Boolean) {
        if (!moved) return
        index = navigator.index
        caption = navigator.caption()
    }
}
