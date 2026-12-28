package com.sia.core

/** One-shot, thread-safe cancel signal for a blocking request. */
class Cancellation {
    private var action: (() -> Unit)? = null

    @Volatile
    var isCancelled = false
        private set

    fun cancel() {
        val pending = synchronized(this) {
            isCancelled = true
            action.also { action = null }
        }
        pending?.invoke()
    }

    /** Registers how to abort the work; runs it at once if [cancel] already happened. */
    fun onCancel(abort: () -> Unit) {
        val runNow = synchronized(this) {
            if (!isCancelled) action = abort
            isCancelled
        }
        if (runNow) abort()
    }
}
