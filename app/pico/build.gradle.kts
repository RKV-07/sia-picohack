plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.sia.pico"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.sia.stepinside"
        minSdk = 35
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        ndk { abiFilters.add("arm64-v8a") }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions { jvmTarget = "11" }
    buildFeatures { compose = true }
}

// Bundle the shared contract files as app assets. Build-time copy only: the repo keeps ONE copy
// (fixtures/ and schema/templates/); the generated directory is a build output.
val sceneAssetsDir = layout.buildDirectory.dir("generated/sia-assets")
val syncSceneAssets by tasks.registering(Copy::class) {
    from(rootProject.file("../fixtures/stack_tower.recursion_fact4.json"))
    from(rootProject.file("../fixtures/halving_hall.binary_search_23.json"))
    from(rootProject.file("../fixtures/room_network.bfs_rooms.json"))
    from(rootProject.file("../schema/templates/stack_tower.manifest.json"))
    from(rootProject.file("../schema/templates/halving_hall.manifest.json"))
    from(rootProject.file("../schema/templates/room_network.manifest.json"))
    into(sceneAssetsDir)
}
android.sourceSets.getByName("main").assets.srcDir(sceneAssetsDir)
tasks.named("preBuild") { dependsOn(syncSceneAssets) }

dependencies {
    implementation(project(":core"))
    implementation("androidx.core:core-ktx:1.13.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")
    implementation(platform("com.pico.spatial:bom:6.3.4"))
    implementation("com.pico.spatial.core:core")
    implementation("com.pico.spatial.ui:platform")
    implementation("com.pico.spatial.ui:foundation")
    implementation("com.pico.spatial.ui:design")
    testImplementation("junit:junit:4.13.2")
}

// Same exclusions as the official template: the Spatial SDK ships its own Compose UI/foundation.
configurations.all {
    resolutionStrategy {
        exclude("androidx.compose.ui", "ui")
        exclude("androidx.compose.ui", "ui-graphics")
        exclude("androidx.compose.ui", "ui-text")
        exclude("androidx.compose.foundation", "foundation")
    }
}
