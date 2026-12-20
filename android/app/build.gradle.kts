plugins {
    id("com.android.application")
    id("com.diffplug.spotless")
    jacoco
}

val appVersionName = "0.2.43"
val appVersionCode = 54

base {
    archivesName.set("tuju-v$appVersionName")
}

android {
    namespace = "com.vanipy.tuju"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.vanipy.tuju"
        minSdk = 26
        targetSdk = 34
        versionCode = appVersionCode
        versionName = appVersionName
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    signingConfigs {
        create("release") {
            val ks = System.getenv("TUJU_KEYSTORE_FILE")
            if (ks != null) {
                storeFile = file(ks)
                storePassword = System.getenv("TUJU_STORE_PASSWORD")
                keyAlias = System.getenv("TUJU_KEY_ALIAS")
                keyPassword = System.getenv("TUJU_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            if (System.getenv("TUJU_KEYSTORE_FILE") != null) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all { it.systemProperty("robolectric.graphicsMode", "NATIVE") }
        }
    }
}

dependencies {
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.14.1") // test-only, not in the APK
}

// The Android half of the check list, the same rule the Python tools have: the unit tests must
// exercise every line and every branch of the app's own code, with no exclusions and no ignore
// list. `sh tools/check-android.sh` is what CI runs.
jacoco {
    toolVersion = "0.8.12"
}

spotless {
    java {
        target("src/**/*.java")
        googleJavaFormat("1.22.0")
        trimTrailingWhitespace()
        endWithNewline()
    }
}

tasks.withType<Test>().configureEach {
    configure<JacocoTaskExtension> {
        // Robolectric needs the no-location classes measured, and the JDK's own generated
        // accessors must stay out of the agent or the test worker dies deserialising its config.
        isIncludeNoLocationClasses = true
        excludes = listOf("jdk.internal.*")
    }
}

// AGP moves its compiled classes between releases, so both known homes are offered and whichever
// the build produced is measured.
val appClasses: (Project) -> FileCollection = { project ->
    project.files(
        project.fileTree("${project.layout.buildDirectory.get()}/intermediates/javac/debug/classes"),
        project.fileTree("${project.layout.buildDirectory.get()}/tmp/kotlin-classes/debug"),
    )
}

tasks.register<JacocoReport>("jacocoTestReport") {
    dependsOn("testDebugUnitTest")
    classDirectories.setFrom(appClasses(project))
    sourceDirectories.setFrom(files("src/main/java"))
    // The exact file, not the build directory: pointing a task at all of `build/` makes Gradle
    // refuse the configuration because other tasks in the same run write there too.
    executionData.setFrom(
        layout.buildDirectory.file(
            "outputs/unit_test_code_coverage/debugUnitTest/testDebugUnitTest.exec",
        ),
    )
    reports {
        xml.required.set(true)
        html.required.set(true)
        csv.required.set(true)
    }
}

tasks.register<JacocoCoverageVerification>("jacocoTestCoverageVerification") {
    dependsOn("testDebugUnitTest")
    classDirectories.setFrom(appClasses(project))
    sourceDirectories.setFrom(files("src/main/java"))
    // The exact file, not the build directory: pointing a task at all of `build/` makes Gradle
    // refuse the configuration because other tasks in the same run write there too.
    executionData.setFrom(
        layout.buildDirectory.file(
            "outputs/unit_test_code_coverage/debugUnitTest/testDebugUnitTest.exec",
        ),
    )
    violationRules {
        rule {
            limit {
                counter = "LINE"
                value = "COVEREDRATIO"
                minimum = "1.0".toBigDecimal()
            }
            limit {
                counter = "BRANCH"
                value = "COVEREDRATIO"
                minimum = "1.0".toBigDecimal()
            }
        }
    }
}
