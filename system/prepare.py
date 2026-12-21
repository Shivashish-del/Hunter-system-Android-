"""Build the database-free Hunter edition from the existing Android source archive."""
import os
import runpy, shutil, sys
from pathlib import Path
from xml.sax.saxutils import escape
root=Path(sys.argv[1]); project=Path(__file__).resolve().parents[1]
runpy.run_path(str(project/'online-v2/prepare.py'),run_name='__main__')
settings=root/'settings.gradle.kts'
settings.write_text(settings.read_text().replace('plugins { id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0" }', ''))
settings_text = settings.read_text()
compose_resolution = """pluginManagement {
    resolutionStrategy {
        eachPlugin {
            if (requested.id.id == "org.jetbrains.kotlin.plugin.compose") {
                useModule("org.jetbrains.kotlin:compose-compiler-gradle-plugin:" + requested.version)
            }
        }
    }
}
"""
if 'requested.id.id == "org.jetbrains.kotlin.plugin.compose"' not in settings_text:
    if "pluginManagement {" in settings_text:
        settings_text = settings_text.replace(
            "pluginManagement {",
            """pluginManagement {
    resolutionStrategy {
        eachPlugin {
            if (requested.id.id == "org.jetbrains.kotlin.plugin.compose") {
                useModule("org.jetbrains.kotlin:compose-compiler-gradle-plugin:" + requested.version)
            }
        }
    }""", 1)
    else:
        settings_text = compose_resolution + settings_text
    settings.write_text(settings_text)

java=root/'app/src/main/java/com/example'
keep={'localai','system','online','ui'}
for p in java.iterdir():
    if p.name not in keep:
        shutil.rmtree(p) if p.is_dir() else p.unlink()
# Cloud inference no longer loads, downloads, or bundles a local GGUF model.
for name in ('GemmaModel.kt', 'NativeLlama.kt', 'ChatPrompt.kt', 'AnswerQuality.kt'):
    (java/'localai'/name).unlink(missing_ok=True)
shutil.rmtree(root/'app/src/main/cpp', ignore_errors=True)
# Remove stale prebuilt llama.cpp binaries as well; cloud inference must not ship local-model code.
for native in (root/'app/src/main/jniLibs').rglob('libhunter_llama_jni.so') if (root/'app/src/main/jniLibs').exists() else []:
    native.unlink()
shutil.rmtree(root/'app/src/main/assets', ignore_errors=True)
for p in (java/'online').iterdir():
    if p.name not in {'HunterTimer.kt','CloudAi.kt','GoalAds.kt'}:p.unlink()
for p in (java/'ui').iterdir():
    if p.name not in {'screens','theme'}:shutil.rmtree(p)
for p in (java/'ui/screens').iterdir():
    if p.name!='HunterAiScreen.kt':p.unlink()
p=java/'ui/screens/HunterAiScreen.kt'
s=p.read_text().replace('import com.example.online.GoalAds\n','')
s='\n'.join(line for line in s.splitlines() if 'GoalAds.privacyOptions' not in line)+'\n'
p.write_text(s)
p=java/'localai/CompactAi.kt';s=p.read_text()
p.write_text(s)
(java/'MainActivity.kt').write_text('''package com.example
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.example.online.GoalAds
import com.example.system.HunterSystemScreen
import com.example.ui.screens.HunterAiScreen
import com.example.ui.theme.MyApplicationTheme
class MainActivity:ComponentActivity(){
 override fun onCreate(savedInstanceState:Bundle?){
  super.onCreate(savedInstanceState)
  if(com.google.firebase.FirebaseApp.getApps(this).isEmpty()){
   val options=com.google.firebase.FirebaseOptions.Builder()
    .setApiKey(getString(R.string.hunter_firebase_api_key))
    .setApplicationId(getString(R.string.hunter_firebase_app_id))
    .setProjectId(getString(R.string.hunter_firebase_project_id))
    .setGcmSenderId(getString(R.string.hunter_firebase_sender_id))
    .build()
   com.google.firebase.FirebaseApp.initializeApp(this,options)
  }
  GoalAds.attach(this)
  setContent{
  MyApplicationTheme{var tab by remember{mutableStateOf(0)}
   Scaffold(bottomBar={NavigationBar{
    NavigationBarItem(selected=tab==0,onClick={tab=0},icon={Text("S")},label={Text("System")})
    NavigationBarItem(selected=tab==1,onClick={tab=1},icon={Text("AI")},label={Text("Hunter AI")})
   }}){padding->Box(Modifier.padding(padding)){if(tab==0)HunterSystemScreen() else HunterAiScreen()}}
  }
 }}
}
''')
(root/'app/src/main/AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
 <uses-permission android:name="android.permission.INTERNET"/>
 <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>
 <uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>
 <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM"/>
 <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED"/>
 <application android:allowBackup="false" android:icon="@mipmap/ic_launcher" android:label="Hunter System" android:theme="@style/Theme.MyApplication">
  <meta-data android:name="com.google.android.gms.ads.APPLICATION_ID" android:value="@string/hunter_ad_app"/>\n  <activity android:name=".MainActivity" android:exported="true" android:windowSoftInputMode="adjustResize"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity>
  <receiver android:name=".online.HunterTimerReceiver" android:exported="false"/>
  <receiver android:name=".system.SystemReminderReceiver" android:exported="false"><intent-filter><action android:name="android.intent.action.BOOT_COMPLETED"/><action android:name="android.intent.action.MY_PACKAGE_REPLACED"/></intent-filter></receiver>
 </application>
</manifest>''')
# Public gateway URL only; provider credentials remain on the backend.
config = {
    "HUNTER_AI_ENDPOINT": os.getenv("HUNTER_AI_ENDPOINT", "").strip().rstrip("/"),
    "HUNTER_FIREBASE_API_KEY": os.getenv("HUNTER_FIREBASE_API_KEY", "").strip(),
    "HUNTER_FIREBASE_APP_ID": os.getenv("HUNTER_FIREBASE_APP_ID", "").strip(),
    "HUNTER_FIREBASE_PROJECT_ID": os.getenv("HUNTER_FIREBASE_PROJECT_ID", "").strip(),
    "HUNTER_FIREBASE_SENDER_ID": os.getenv("HUNTER_FIREBASE_SENDER_ID", "").strip(),
}
missing = [name for name, value in config.items() if not value]
if missing and os.getenv("HUNTER_BUILD_VALIDATION_ONLY") == "true":
    # CI may compile/test without owner credentials. These values are deliberately
    # nonfunctional and must never be used for a release or distributed APK.
    validation = {
        "HUNTER_AI_ENDPOINT": "https://validation.invalid",
        "HUNTER_FIREBASE_API_KEY": "ci-only-no-project",
        "HUNTER_FIREBASE_APP_ID": "1:0:android:ci-only",
        "HUNTER_FIREBASE_PROJECT_ID": "ci-only-no-project",
        "HUNTER_FIREBASE_SENDER_ID": "0",
    }
    config.update({key: value for key, value in validation.items() if not config[key]})
    missing = [name for name, value in config.items() if not value]
if missing:
    raise RuntimeError("Missing required cloud AI client configuration: " + ", ".join(missing))
if not config["HUNTER_AI_ENDPOINT"].startswith("https://"):
    raise RuntimeError("HUNTER_AI_ENDPOINT must use HTTPS")
values = root/'app/src/main/res/values'
values.mkdir(parents=True, exist_ok=True)
resources = {
    "hunter_ai_endpoint": config["HUNTER_AI_ENDPOINT"],
    "hunter_firebase_api_key": config["HUNTER_FIREBASE_API_KEY"],
    "hunter_firebase_app_id": config["HUNTER_FIREBASE_APP_ID"],
    "hunter_firebase_project_id": config["HUNTER_FIREBASE_PROJECT_ID"],
    "hunter_firebase_sender_id": config["HUNTER_FIREBASE_SENDER_ID"],
}
xml = "<resources>" + "".join(
    '<string name="' + name + '" translatable="false">' + escape(value) + '</string>'
    for name, value in resources.items()
) + "</resources>"
(values/'hunter_cloud_ai.xml').write_text(xml, encoding="utf-8")
(root/'build.gradle.kts').write_text('''plugins {
 alias(libs.plugins.android.application) apply false
 alias(libs.plugins.kotlin.compose) apply false
}
''')
(root/'app/build.gradle.kts').write_text('''plugins {
 alias(libs.plugins.android.application)
 alias(libs.plugins.kotlin.compose)
}
android {
 namespace = "com.example"
 compileSdk = 36
 ndkVersion = "27.2.12479018"
 defaultConfig {
  applicationId = "com.aistudio.hunterindris.xrtz.offline"
  minSdk = 26
  targetSdk = 36
  versionCode = 1
  versionName = "3.2-cloud-ai-preview"
  ndk { abiFilters += "arm64-v8a" }
 }
 compileOptions { sourceCompatibility = JavaVersion.VERSION_11; targetCompatibility = JavaVersion.VERSION_11 }
 buildFeatures { compose = true; buildConfig = true }
}
dependencies {
 implementation(platform(libs.androidx.compose.bom))
 implementation(libs.androidx.activity.compose)
 implementation(libs.androidx.compose.material3)
 implementation(libs.androidx.compose.ui)
 implementation(libs.androidx.compose.ui.tooling.preview)
 implementation(libs.androidx.core.ktx)
 implementation(libs.kotlinx.coroutines.android)
 implementation(libs.moshi.kotlin)
 implementation("com.google.firebase:firebase-auth:23.2.1")
 implementation("com.squareup.okhttp3:okhttp:4.12.0")
 implementation("com.google.android.gms:play-services-ads:25.4.0")
 implementation("com.google.android.ump:user-messaging-platform:4.0.0")
 testImplementation(libs.junit)
 testImplementation(libs.kotlinx.coroutines.test)
}
''')
# Exclude legacy DB-dependent tests; run the independent System contract/game suite.
tests=root/'app/src/test'
for p in tests.rglob('*.kt'):
    if p.name not in {'HunterSystemTest.kt', 'HunterAiCoreTest.kt', 'OfflineFactsTest.kt', 'QuickMathTest.kt'}:p.unlink()
for p in java.rglob('*.kt'):
    assert 'androidx.room' not in p.read_text(),p
print('Database-free cloud AI edition prepared')
