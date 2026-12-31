package com.sia.core

import java.io.FileNotFoundException

/**
 * Discovers and loads the bundled scenes and template manifests through caller-supplied readers, so
 * the Android app passes `context.assets` and tests pass fakes or classpath resources. Never throws
 * from [list] or [load].
 */
object SceneBundle {
    /** Asset directories filled from fixtures/ and schema/templates/ at build time. */
    const val SCENE_DIR = "fixtures"
    const val TEMPLATE_DIR = "templates"

    private const val MANIFEST_SUFFIX = ".manifest.json"
    private val templateIdPattern = Regex("^[a-z][a-z0-9_]*$")
    private val sceneNamePattern = Regex("^[A-Za-z0-9][A-Za-z0-9_.-]*$")

    sealed interface Result {
        data class Loaded(val scene: Scene, val manifest: TemplateManifest) : Result
        data class Failed(val message: String) : Result
    }

    fun manifestAssetName(templateId: String) = "$templateId$MANIFEST_SUFFIX"

    /** Path inside the app assets for a bare file name. */
    fun assetPath(fileName: String) =
        if (fileName.endsWith(MANIFEST_SUFFIX)) "$TEMPLATE_DIR/$fileName" else "$SCENE_DIR/$fileName"

    /** Sorted file names of the bundled scenes; empty if the directory cannot be listed. */
    fun list(listDirectory: (directory: String) -> List<String>): List<String> =
        try {
            listDirectory(SCENE_DIR).filter { it.endsWith(".json") && sceneNamePattern.matches(it) }.sorted()
        } catch (e: Exception) {
            emptyList()
        }

    /** Reads and checks one template manifest. The id selects a file name, so it is validated first. */
    fun readManifest(read: (assetName: String) -> String, templateId: String): TemplateManifest {
        if (!templateIdPattern.matches(templateId)) throw SceneFormatException("Bad template id $templateId")
        val text = try {
            read(manifestAssetName(templateId))
        } catch (e: FileNotFoundException) {
            throw SceneFormatException("No bundled manifest for template '$templateId'", e)
        }
        return SceneLoader.parseManifest(text)
    }

    /** [sceneName] is a bundled file name, with or without ".json". */
    fun load(read: (assetName: String) -> String, sceneName: String): Result {
        if (!sceneNamePattern.matches(sceneName)) return Result.Failed("Invalid scene name '$sceneName'")
        val fileName = if (sceneName.endsWith(".json")) sceneName else "$sceneName.json"
        return try {
            val text = try {
                read(fileName)
            } catch (e: FileNotFoundException) {
                return Result.Failed("No bundled scene named '$sceneName'")
            }
            val raw = SceneLoader.parseSceneUnchecked(text)
            val manifest = readManifest(read, raw.template)
            Result.Loaded(SceneLoader.check(raw, manifest), manifest)
        } catch (e: SceneFormatException) {
            Result.Failed("Invalid scene '$sceneName': ${e.message}")
        } catch (e: Exception) { // I/O error, bad encoding
            Result.Failed("Cannot read scene '$sceneName': ${e.message ?: e.javaClass.simpleName}")
        }
    }
}
