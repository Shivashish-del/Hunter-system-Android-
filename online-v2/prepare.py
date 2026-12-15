"""Apply reviewable online-v2 source changes to the existing Android archive."""
import os, re, shutil, sys, base64, json
from pathlib import Path
from xml.sax.saxutils import escape
root = Path(sys.argv[1])
shutil.copytree(Path(__file__).parent / "overlay", root, dirs_exist_ok=True)
def edit(path, fn):
    p = root / path
    original = p.read_text(encoding="utf-8")
    result = fn(original)
    if original == result: raise RuntimeError("No change made to " + path)
    p.write_text(result, encoding="utf-8")
def once(s, old, new):
    if s.count(old) != 1: raise RuntimeError("Unexpected source pattern: " + old[:80])
    return s.replace(old, new, 1)
def gradle(s):
    s, n = re.subn(r'(?m)^    ndk \{ abiFilters.*\}\n', '', s)
    assert n == 1
    s, n = re.subn(r'(?ms)^  externalNativeBuild \{\n    cmake \{\n.*?^    \}\n  \}\n', '', s)
    assert n == 1
    s = once(s, 'versionName = "1.1-local-ai"', 'versionName = "2.0-online-ai"')
    s = once(s, 'versionCode = 1', 'versionCode = 2')
    s = once(s, 'dependencies {', 'dependencies {\n  implementation("com.google.firebase:firebase-auth")\n  implementation("com.google.android.gms:play-services-ads:25.4.0")\n  implementation("com.google.android.ump:user-messaging-platform:4.0.0")')
    return s
edit("app/build.gradle.kts", gradle)
def manifest(s):
    s = once(s, '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
        '<uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />\n    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />')
    s = once(s, '<activity\n', '<meta-data android:name="com.google.android.gms.ads.APPLICATION_ID" android:value="@string/hunter_ad_app" />\n        <receiver android:name=".online.HunterTimerReceiver" android:exported="false" />\n        <activity\n')
    return s
edit("app/src/main/AndroidManifest.xml", manifest)
def main(s):
    s = once(s, 'import android.content.Intent', 'import android.content.Intent\nimport com.example.online.GoalAds\nimport androidx.compose.material3.FloatingActionButton')
    s = once(s, '        enableEdgeToEdge()', '        enableEdgeToEdge()\n        GoalAds.attach(this)')
    s = once(s, '"Local Hunter AI"', '"Hunter AI"')
    s = once(s, '            bottomBar = {', '            floatingActionButton = {\n                if (!showPrimaryNav) FloatingActionButton(onClick = { viewModel.navigateTo(AppScreen.HUNTER_AI) }) {\n                    Icon(Icons.Default.AutoAwesome, contentDescription = "Open Hunter AI")\n                }\n            },\n            bottomBar = {')
    return s
edit("app/src/main/java/com/example/MainActivity.kt", main)
edit("app/src/main/java/com/example/ui/viewmodel/HunterViewModel.kt", lambda s: once(s, 'val insertedId = repository.saveHabit(newHabit)', 'val insertedId = repository.saveHabit(newHabit)\n                if (insertedId > 0L) com.example.online.GoalAds.onNewGoalSaved()'))
for path in ["app/src/main/cpp","app/src/main/java/com/example/localai"]:
    shutil.rmtree(root/path, ignore_errors=True)
for p in root.rglob("*.gguf"): p.unlink()
app_id = os.getenv("ADMOB_APP_ID","")
unit = os.getenv("ADMOB_AD_UNIT","")
if os.getenv("ENABLE_LIVE_ADS") != "true":
    app_id, unit = "ca-app-pub-3940256099942544~3347511713", "ca-app-pub-3940256099942544/1033173712"
else:
    assert re.fullmatch(r"ca-app-pub-\d{16}~\d{10}", app_id)
    assert re.fullmatch(r"ca-app-pub-\d{16}/\d{10}", unit)
    assert "3940256099942544" not in app_id + unit
    assert app_id.split("~")[0] == unit.split("/")[0]
endpoint = os.getenv("HUNTER_AI_ENDPOINT","").strip().rstrip("/")
if endpoint and not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d+)?(?:/[A-Za-z0-9._/-]*)?",endpoint):
    raise RuntimeError("AI endpoint must be HTTPS")
values = root/"app/src/main/res/values/hunter_online.xml"
values.write_text('<resources>\n' + ''.join('<string name="'+k+'" translatable="false">'+escape(v)+'</string>\n' for k,v in {"hunter_ai_endpoint":endpoint,"hunter_ad_app":app_id,"hunter_ad_unit":unit}.items())+'</resources>\n',encoding="utf-8")
firebase = os.getenv("FIREBASE_ANDROID_CONFIG_B64","")
if firebase:
    raw = base64.b64decode(firebase,validate=True)
    config = json.loads(raw)
    assert any(c.get("client_info",{}).get("android_client_info",{}).get("package_name") == "com.aistudio.hunterindris.xrtz" for c in config["client"])
    (root/"app/google-services.json").write_bytes(raw)
print("Online-only overlay prepared; endpoint configured:", bool(endpoint), "Firebase configured:", bool(firebase))
