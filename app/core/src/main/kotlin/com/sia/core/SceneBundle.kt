package com.sia.core

/**
 * Loads the bundled scene + its template manifest through a caller-supplied reader, so the
 * Android app passes `context.assets` and tests pass classpath resources. Never throws.
 */
object SceneBundle {
    /** Same file as fixtures/ (copied into app assets at build time, never committed). */
    const val DEFAULT_SCENE_ASSET = "stack_tower.recursion_fact4.json"

    sealed interface Result {
        data class Loaded(val scene: Scene, val manifest: TemplateManifest) : Result
        data class Failed(val message: String) : Result
    }

    fun manifestAssetName(templateId: String) = "$templateId.manifest.json"

    fun load(read: (assetName: String) -> String, sceneAsset: String = DEFAULT_SCENE_ASSET): Result =
        try {
            val raw = SceneLoader.parseSceneUnchecked(read(sceneAsset))
            // The template id selects a file name, so only accept the schema's id alphabet.
            if (!Regex("^[a-z][a-z0-9_]*$").matches(raw.template)) {
                throw SceneFormatException("Bad template id ${raw.template}")
            }
            val manifest = SceneLoader.parseManifest(read(manifestAssetName(raw.template)))
            Result.Loaded(SceneLoader.check(raw, manifest), manifest)
        } catch (e: SceneFormatException) {
            Result.Failed("Invalid scene: ${e.message}")
        } catch (e: Exception) { // missing asset, I/O error, bad encoding
            Result.Failed("Cannot read scene assets: ${e.message ?: e.javaClass.simpleName}")
        }
}
