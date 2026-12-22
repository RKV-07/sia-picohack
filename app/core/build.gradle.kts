import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("java-library")
    id("org.jetbrains.kotlin.jvm")
    id("org.jetbrains.kotlin.plugin.serialization")
}

// :pico is an Android module compiled for Java 11, so this library must not target anything newer.
java {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
}
kotlin { compilerOptions { jvmTarget.set(JvmTarget.JVM_11) } }

dependencies {
    api("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    testImplementation(kotlin("test"))
}

// Single source of truth: tests read the shared repo files directly (no copies).
sourceSets.test {
    resources.srcDir("../../fixtures")
    resources.srcDir("../../schema/templates")
}

tasks.test { useJUnitPlatform() }
