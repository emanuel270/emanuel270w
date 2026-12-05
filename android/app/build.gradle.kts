plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val generatedLegalAssets = layout.buildDirectory.dir("generated/legal-assets")
val copyLegalAssets = tasks.register<Copy>("copyLegalAssets") {
    from(rootProject.projectDir.parentFile) {
        include("LICENSE", "THIRD_PARTY_NOTICES.md")
    }
    into(generatedLegalAssets)
}

android {
    namespace = "org.bedrockseed2d"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    defaultConfig {
        applicationId = "org.bedrockseed2d"
        minSdk = 26
        targetSdk = 35
        versionCode = 242
        versionName = "2.4.2"

        externalNativeBuild {
            cmake {
                cppFlags += listOf("-std=c++17", "-O3")
                arguments += listOf(
                    "-DANDROID_STL=c++_shared",
                    "-DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON",
                )
            }
        }
        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64")
        }
    }

    sourceSets.getByName("main").assets.srcDir(generatedLegalAssets)

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
}

tasks.named("preBuild").configure {
    dependsOn(copyLegalAssets)
}
