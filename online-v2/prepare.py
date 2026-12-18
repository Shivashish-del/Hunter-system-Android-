"""Prepare the compact local AI Android variant."""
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
    s = once(s, "  namespace = ", '  ndkVersion = "27.2.12479018"\n  namespace = ')
    s = once(s, 'versionName = "1.1-local-ai"', 'versionName = "3.1-hunter-intelligence-compact"')
    s = once(s, 'versionCode = 1', 'versionCode = 7')
    s = once(s, 'dependencies {', 'dependencies {\n  implementation("com.google.android.gms:play-services-ads:25.4.0")\n  implementation("com.google.android.ump:user-messaging-platform:4.0.0")')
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
(root/"app/src/main/java/com/example/online/CloudAi.kt").unlink(missing_ok=True)
(root/"app/src/main/java/com/example/localai/LocalAiEngine.kt").unlink(missing_ok=True)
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
values = root/"app/src/main/res/values/hunter_online.xml"
values.write_text('<resources>\n' + ''.join('<string name="'+k+'" translatable="false">'+escape(v)+'</string>\n' for k,v in {"hunter_ad_app":app_id,"hunter_ad_unit":unit}.items())+'</resources>\n',encoding="utf-8")
print("Compact local AI overlay prepared")

def tune_native(s):
    s = once(s, '        cp.n_batch = (uint32_t) std::min(256, engine->context_tokens);\n        cp.n_ubatch = cp.n_batch;', '        cp.n_batch = (uint32_t) engine->context_tokens;\n        cp.n_ubatch = (uint32_t) std::min(256, engine->context_tokens);')
    s = once(s, '        llama_sampler_chain_add(sampler, llama_sampler_init_temp', '        llama_sampler_chain_add(sampler, llama_sampler_init_top_k(50));\n        llama_sampler_chain_add(sampler, llama_sampler_init_penalties(llama_vocab_n_tokens(vocab), 64, 1.18f, 0.12f, 0.0f));\n        llama_sampler_chain_add(sampler, llama_sampler_init_top_p(0.90f, 1));\n        llama_sampler_chain_add(sampler, llama_sampler_init_temp')
    # The pinned llama_sampler_sample already accepts each selected token.
    s = once(s, '            llama_sampler_accept(sampler, token);\n', '')
    s = once(s, 'struct Engine { llama_model * model = nullptr; int context_tokens = 512; int threads = 2; };',
        'struct Engine { llama_model * model = nullptr; llama_context * ctx = nullptr; int context_tokens = 512; int threads = 2; ~Engine() { if (ctx) llama_free(ctx); if (model) llama_model_free(model); } };')
    s = once(s, '''        llama_model * model = llama_model_load_from_file(path.c_str(), params);
        if (!model) throw std::runtime_error("llama.cpp could not load this GGUF model");
        auto * engine = new Engine();
        engine->model = model;
        engine->context_tokens = std::max(128, std::min(2048, (int) contextTokens));
        engine->threads = std::max(1, std::min(4, (int) threads));
        set_error("");
        return reinterpret_cast<jlong>(engine);''', '''        auto engine = std::make_unique<Engine>();
        engine->model = llama_model_load_from_file(path.c_str(), params);
        if (!engine->model) throw std::runtime_error("llama.cpp could not load this GGUF model");
        engine->context_tokens = std::max(128, std::min(2048, (int) contextTokens));
        engine->threads = std::max(1, std::min(4, (int) threads));
        llama_context_params cp = llama_context_default_params();
        cp.n_ctx = (uint32_t) engine->context_tokens;
        cp.n_batch = (uint32_t) engine->context_tokens;
        cp.n_ubatch = (uint32_t) std::min(256, engine->context_tokens);
        cp.n_threads = engine->threads; cp.n_threads_batch = engine->threads;
        engine->ctx = llama_init_from_model(engine->model, cp);
        if (!engine->ctx) throw std::runtime_error("Could not allocate inference context; reduce context size");
        set_error("");
        return reinterpret_cast<jlong>(engine.release());''')
    s = once(s, '''        llama_context_params cp = llama_context_default_params();
        cp.n_ctx = (uint32_t) engine->context_tokens;
        cp.n_batch = (uint32_t) engine->context_tokens;
        cp.n_ubatch = (uint32_t) std::min(256, engine->context_tokens);
        cp.n_threads = engine->threads; cp.n_threads_batch = engine->threads;
        llama_context * ctx = llama_init_from_model(engine->model, cp);
        if (!ctx) throw std::runtime_error("Could not allocate inference context; reduce context size");
''', '        llama_memory_clear(llama_get_memory(engine->ctx), false);\n')
    s = s.replace('llama_decode(ctx,', 'llama_decode(engine->ctx,').replace('llama_sampler_sample(sampler, ctx,', 'llama_sampler_sample(sampler, engine->ctx,')
    s = once(s, 'llama_sampler_free(sampler); llama_free(ctx); throw std::runtime_error("Prompt evaluation failed");', 'llama_sampler_free(sampler); throw std::runtime_error("Prompt evaluation failed");')
    s = once(s, 'llama_sampler_free(sampler); llama_free(ctx);', 'llama_sampler_free(sampler);')
    s = once(s, 'if (engine) { if (engine->model) llama_model_free(engine->model); delete engine; }', 'delete engine;')
    s = once(s, '''extern "C" JNIEXPORT jstring JNICALL
Java_com_example_localai_NativeLlama_nativeGenerate(JNIEnv * env, jobject, jlong handle, jstring jprompt, jint maxTokens, jfloat temperature) {''', '''extern "C" JNIEXPORT jstring JNICALL
Java_com_example_localai_NativeLlama_nativeGenerate(JNIEnv * env, jobject, jlong handle, jstring jprompt, jint maxTokens, jfloat temperature, jobject jsink) {''')
    s = once(s, '        std::string output; std::vector<char> piece(256);', '''        std::string output; std::vector<char> piece(256);
        jmethodID on_partial = nullptr;
        if (jsink) {
            jclass sink_class = env->GetObjectClass(jsink);
            on_partial = env->GetMethodID(sink_class, "onPartial", "(Ljava/lang/String;)V");
            env->DeleteLocalRef(sink_class);
            if (!on_partial) { llama_sampler_free(sampler); return nullptr; }
        }''')
    s = once(s, '            if (n > 0) output.append(piece.data(), (size_t) n);', '''            if (n > 0) output.append(piece.data(), (size_t) n);
            // Send cumulative text after the first token and then every four tokens.
            // Avoid sending a truncated UTF-8 sequence to JNI.
            if (on_partial && (i == 0 || (i + 1) % 4 == 0) && utf8_complete(output)) {
                jstring partial = env->NewStringUTF(output.c_str());
                if (!partial) { llama_sampler_free(sampler); return nullptr; }
                env->CallVoidMethod(jsink, on_partial, partial);
                env->DeleteLocalRef(partial);
                if (env->ExceptionCheck()) { llama_sampler_free(sampler); return nullptr; }
            }''')
    s = once(s, 'std::vector<llama_token> tokenize(const llama_vocab * vocab, const std::string & prompt) {', '''bool utf8_complete(const std::string & value) {
    if (value.empty()) return false;
    size_t i = value.size(); int continuation = 0;
    while (i > 0 && ((unsigned char) value[i - 1] & 0xc0) == 0x80) { --i; ++continuation; }
    if (i == 0) return false;
    const unsigned char lead = (unsigned char) value[i - 1];
    const int expected = (lead & 0x80) == 0 ? 0 : (lead & 0xe0) == 0xc0 ? 1 :
                         (lead & 0xf0) == 0xe0 ? 2 : (lead & 0xf8) == 0xf0 ? 3 : -1;
    return expected >= 0 && continuation == expected;
}
std::vector<llama_token> tokenize(const llama_vocab * vocab, const std::string & prompt) {''')
    return s
edit("app/src/main/cpp/hunter_llama_jni.cpp", tune_native)

# Immutable artifact identity. A fine-tuned GGUF can replace the baseline only
# through a reviewed HTTPS URL, file size and SHA-256 supplied together.
base_url = "https://huggingface.co/ggml-org/gemma-3-270m-it-qat-GGUF/resolve/6ce4ddddcdf37dbc7643261681a33fa29efff3b4/gemma-3-270m-it-qat-Q4_0.gguf"
base_sha = "3626e245220ca4a1c5911eb4010b3ecb7bdbf5bc53c79403c21355354d1e2dc6"
custom = [os.getenv(k,"").strip() for k in ("HUNTER_MODEL_URL","HUNTER_MODEL_SHA256","HUNTER_MODEL_BYTES")]
template = os.getenv("HUNTER_MODEL_TEMPLATE", "gemma").strip().lower()
assert template in {"gemma", "qwen"}
if os.getenv("HUNTER_IMPORT_ONLY") == "true":
    url, sha, size = custom
    assert not url and re.fullmatch(r"[0-9a-f]{64}",sha)
    assert 10000000 <= int(size) <= 1200000000
    label = os.getenv("HUNTER_MODEL_LABEL", "Hunter local model preview")
elif any(custom):
    assert all(custom), "Set all three trained-model variables together"
    url, sha, size = custom
    assert url.startswith("https://") and re.fullmatch(r"[0-9a-f]{64}",sha)
    assert 100000000 <= int(size) <= 1500000000
    label = os.getenv("HUNTER_MODEL_LABEL", "Hunter model candidate")
else:
    url, sha, size, label = base_url, base_sha, "241410624", "Gemma 3 270M base preview"
license_name = "Apache 2.0" if template == "qwen" else "Gemma Terms of Use"
license_url = "https://www.apache.org/licenses/LICENSE-2.0" if template == "qwen" else "https://ai.google.dev/gemma/terms"
(root/"app/src/main/res/values/hunter_gemma.xml").write_text('<resources>\n'+''.join('<string name="'+k+'" translatable="false">'+escape(v)+'</string>\n' for k,v in {"hunter_gemma_url":url,"hunter_gemma_sha256":sha,"hunter_gemma_bytes":size,"hunter_gemma_label":label,"hunter_model_template":template,"hunter_model_license_name":license_name,"hunter_model_license_url":license_url}.items())+'</resources>\n',encoding="utf-8")
assets=root/"app/src/main/assets"
assets.mkdir(parents=True,exist_ok=True)
(assets/"Model-NOTICE.txt").write_text(label+" is provided under "+license_name+"; see "+license_url+"\n",encoding="utf-8")
if template == "qwen":
    shutil.copyfile(Path(__file__).resolve().parents[1]/"system/licenses/Qwen-LICENSE.txt", assets/"Qwen-LICENSE.txt")
