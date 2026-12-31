package com.sia.core

/** What the app window is showing. */
sealed interface Screen {
    data object Prompt : Screen
    data class Picker(val error: String? = null) : Screen
    /** [ticket] identifies one request, so a late result cannot move a newer screen. */
    data class Generating(val prompt: String, val ticket: Int) : Screen
    data class Tour(val envelope: SceneEnvelope, val manifest: TemplateManifest, val note: String? = null) : Screen
    data class Failed(val prompt: String, val message: String) : Screen
}

/**
 * Immutable screen navigation. Every action returns the next state, or `this` when the action does
 * not apply to the current screen (double taps, stale results).
 */
data class AppFlow(val screen: Screen = Screen.Prompt, val lastTicket: Int = 0) {
    fun showPrompt(): AppFlow = copy(screen = Screen.Prompt)

    fun openPicker(): AppFlow = if (screen is Screen.Generating) this else copy(screen = Screen.Picker())

    /** Result of loading the scene picked in the picker. A failure keeps the picker open. */
    fun select(result: SceneBundle.Result): AppFlow {
        if (screen !is Screen.Picker) return this
        return when (result) {
            is SceneBundle.Result.Loaded -> copy(
                screen = Screen.Tour(
                    SceneEnvelope(result.scene, emptyMap(), source = "fallback", traceId = "offline-showcase"),
                    result.manifest,
                    note = "Offline showcase scene",
                ),
            )
            is SceneBundle.Result.Failed -> copy(screen = Screen.Picker(result.message))
        }
    }

    fun startGeneration(prompt: String): AppFlow {
        val text = prompt.trim()
        if (text.isEmpty() || (screen !is Screen.Prompt && screen !is Screen.Failed)) return this
        val ticket = lastTicket + 1
        return AppFlow(Screen.Generating(text, ticket), ticket)
    }

    fun finishGeneration(ticket: Int, result: GenerationResult): AppFlow {
        val current = screen as? Screen.Generating ?: return this
        if (current.ticket != ticket) return this
        return copy(
            screen = when (result) {
                is GenerationResult.Success -> Screen.Tour(result.envelope, result.manifest)
                is GenerationResult.Failure -> Screen.Failed(current.prompt, result.message)
            },
        )
    }

    fun cancelGeneration(): AppFlow = if (screen is Screen.Generating) showPrompt() else this
}
