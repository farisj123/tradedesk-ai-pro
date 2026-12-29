plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }

android {
    namespace = "com.farisjaved.tradedesk"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.farisjaved.tradedesk"
        minSdk = 26
        targetSdk = 35
        versionCode = 2
        versionName = "1.0.1"
        buildConfigField("String", "API_BASE_URL", "\"https://tradedesk-ai-pro.onrender.com\"")
    }
    buildTypes {
        release { isMinifyEnabled = true; isShrinkResources = true; proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro") }
        debug { isMinifyEnabled = false }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
    packaging { resources.excludes += setOf("/META-INF/{AL2.0,LGPL2.1}") }
}

dependencies {
    // Framework-only UI/networking: small APK, no third-party runtime deps.
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}
