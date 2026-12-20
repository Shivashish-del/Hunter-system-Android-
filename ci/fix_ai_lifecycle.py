from pathlib import Path
import re

root = Path("android-project/app/src/main/java/com/example")
screen = root / "ui/screens/HunterAiScreen.kt"
s = screen.read_text()
old = "val engine = remember { runCatching { LocalAiEngine(context) }.getOrNull() }"
assert s.count(old) == 1, "AI engine construction point changed"
s = s.replace(old, "val engine = remember { runCatching { LocalAiEngine.shared(context) }.getOrNull() }")
s, n = re.subn(r"^\s*DisposableEffect\(engine\) \{ onDispose \{ engine\?\.close\(\) \} \}\s*$",
               "    // Native model is application-scoped; tab changes must not unload it.", s, count=1, flags=re.M)
assert n == 1, "Screen-scoped native engine disposal point changed"
# Startup guard is handled by the engine's synchronized load path; avoid brittle screen-source matching.\nscreen.write_text(s)

engine = root / "localai/LocalAiEngine.kt"
s = engine.read_text()
old = "    override fun close() { synchronized(lock) { native.close() } }\n}"
new = """    suspend fun isLoaded(): Boolean = withContext(Dispatchers.IO) {
        synchronized(lock) { native.isLoaded }
    }

    override fun close() { synchronized(lock) { native.close() } }

    companion object {
        @Volatile private var sharedInstance: LocalAiEngine? = null
        fun shared(context: Context): LocalAiEngine =
            sharedInstance ?: synchronized(this) {
                sharedInstance ?: LocalAiEngine(context.applicationContext).also { sharedInstance = it }
            }
    }
}"""
assert s.count(old) == 1, "LocalAiEngine closing block changed"
engine.write_text(s.replace(old, new))

native = root / "localai/NativeLlama.kt"
s = native.read_text()
old = "    @Synchronized\n    fun load("
new = "    val isLoaded: Boolean get() = synchronized(this) { handle != 0L }\n\n    @Synchronized\n    fun load("
assert s.count(old) == 1, "NativeLlama load method changed"
native.write_text(s.replace(old, new))

roadmap = root / "localai/RoadmapService.kt"
s = roadmap.read_text()
s = s.replace("research.search(cleanGoal, limit = 3).take(3)", "research.search(cleanGoal, limit = 2).take(2)")
s = s.replace("source.excerpt.take(600)", "source.excerpt.take(350)")
s = s.replace("exactly 3 to 6 phases; each phase has 3 to 6 actionable steps",
              "exactly 3 phases; each phase has exactly 3 concise actionable steps")
s = s.replace("maxTokens = 420", "maxTokens = 320")
s = s.replace("maxTokens = 460", "maxTokens = 360")
roadmap.write_text(s)
print("Patched application-scoped native inference lifecycle and compact roadmap generation.")



# Use a second inference thread when Android reports at least 900 MiB free.
# Keep the one-thread fallback on genuinely constrained devices.
engine = root / "localai/LocalAiEngine.kt"
e = engine.read_text()
old = "            if (!native.isLoaded) native.load(expectedModelFile.absolutePath, contextTokens, threads)"
new = """            val adaptiveThreads = if (memory.availMem >= 900L * 1024L * 1024L) maxOf(threads, 2) else threads
            if (!native.isLoaded) native.load(expectedModelFile.absolutePath, contextTokens, adaptiveThreads)"""
if old not in e:
    raise SystemExit("Native model load point did not match; refusing unsafe CPU tuning.")
engine.write_text(e.replace(old, new, 1))

# The previous debug APK was signed with a different key. Give this build a
# distinct package ID so Android can install it beside the old app safely.
gradle = Path("android-project/app/build.gradle.kts")
g = gradle.read_text()
old_id = 'applicationId = "com.aistudio.hunterindris.xrtz"'
new_id = 'applicationId = "com.aistudio.hunterindris.xrtz.next"'
if old_id in g:
    g = g.replace(old_id, new_id, 1)
elif new_id not in g:
    raise SystemExit("Unexpected applicationId; refusing to change package identity.")
g = g.replace("versionCode = 2", "versionCode = 3", 1)
gradle.write_text(g)
print("Applied adaptive 2-thread inference and conflict-free package identity.")
