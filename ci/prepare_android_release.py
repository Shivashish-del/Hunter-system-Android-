from pathlib import Path
p=Path("android-project/app/src/main/java/com/example/localai/LocalAiEngine.kt")
s=p.read_text()
marker="    suspend fun loadModel(contextTokens: Int = 1024, threads: Int = 1)"
method="""    /** Installs the APK-bundled, pinned Qwen GGUF into private storage and verifies it. */
    suspend fun ensureBundledModel() = withContext(Dispatchers.IO) {
        synchronized(lock) {
            val target = expectedModelFile
            val expected = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
            fun hash(file: File): String {
                val digest = MessageDigest.getInstance("SHA-256")
                file.inputStream().buffered().use { input ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) { val n = input.read(buffer); if (n < 0) break; digest.update(buffer, 0, n) }
                }
                return digest.digest().joinToString("") { "%02x".format(it) }
            }
            fun valid(file: File): Boolean = file.isFile && file.length() >= 450_000_000L &&
                hash(file) == expected && file.inputStream().use { input ->
                    val magic = ByteArray(4)
                    input.read(magic) == 4 && magic.contentEquals(byteArrayOf(0x47, 0x47, 0x55, 0x46))
                }
            if (valid(target)) return@synchronized
            target.parentFile?.mkdirs()
            check((target.parentFile?.usableSpace ?: 0L) >= 482_000_000L) { "Not enough free storage for bundled Qwen model." }
            val temp = File(target.parentFile, target.name + ".installing")
            try {
                val digest = MessageDigest.getInstance("SHA-256")
                appContext.assets.open("models/qwen2.5-0.5b-instruct-q4_k_m.gguf").buffered().use { input ->
                    temp.outputStream().buffered().use { output ->
                        val buffer = ByteArray(1024 * 1024)
                        while (true) { val n = input.read(buffer); if (n < 0) break; output.write(buffer, 0, n); digest.update(buffer, 0, n) }
                    }
                }
                check(digest.digest().joinToString("") { "%02x".format(it) } == expected && valid(temp)) {
                    "Bundled Qwen GGUF checksum or file validation failed."
                }
                if (target.exists()) check(target.delete()) { "Could not replace invalid model." }
                check(temp.renameTo(target)) { "Could not activate verified model." }
            } catch (e: Exception) { temp.delete(); throw e }
        }
    }

"""
if marker not in s: raise SystemExit("loadModel marker not found")
if "ensureBundledModel()" not in s: s=s.replace(marker,method+marker)
p.write_text(s)

p=Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s=p.read_text()
old='LaunchedEffect(engine) { if (engine != null && engine.isModelAvailable()) status = "Model already installed. Tap Load model." }'
new='''LaunchedEffect(engine) {
        if (engine != null) {
            busy = true
            try {
                if (engine.isLoaded()) {
                    loaded = true
                    status = "LOCAL AI READY — native model is already loaded."
                } else {
                    status = "Installing bundled Qwen GGUF into private app storage…"
                    engine.ensureBundledModel()
                    status = "GGUF installed and SHA-256 verified. Loading native inference engine…"
                    engine.loadModel(contextTokens = memoryProfile.contextTokens, threads = memoryProfile.threads)
                    status = "Testing local Qwen inference…"
                    check(engine.chat("Reply with exactly READY", maxTokens = 8, temperature = 0.1f).isNotBlank()) { "Local inference self-test failed." }
                    loaded = true
                    processPssMb = Debug.getPss() / 1024L
                    status = "LOCAL AI READY — GGUF checksum verified, native engine loaded, inference self-test passed."
                }
            } catch (e: Exception) {
                loaded = false
                status = "AI STARTUP ERROR: ${e.message ?: "Unknown error"}"
            } finally { busy = false }
        }
    }'''
if old not in s: raise SystemExit("startup block not found")
s=s.replace(old,new)
s=s.replace('enabled = loaded && !busy && goal.trim().length >= 3','enabled = loaded && !busy && goal.trim().length >= 3')
s=s.replace('''            enabled = loaded && !busy && goal.trim().length >= 3
        )''','''            enabled = loaded && !busy && goal.trim().length >= 3
        )''')
# The goal editor must not be gated on model readiness; users can type during startup.
s=s.replace('''            enabled = loaded && !busy
        )''','''            enabled = !busy
        )''')
# Hide the obsolete manual import/download/load controls; model setup is automatic.
s=s.replace('''                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = {''','''                if (false) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = {''',1)
# Hide optional research toggle and explain mandatory research.
s=s.replace('''        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Checkbox(checked = useInternetResearch, onCheckedChange = { useInternetResearch = it }, enabled = !busy)''','''        if (false) Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Checkbox(checked = useInternetResearch, onCheckedChange = { useInternetResearch = it }, enabled = !busy)''',1)
s=s.replace('Use optional internet research','Mandatory internet research')
s=s.replace('If offline or blocked, generation falls back to local knowledge.','If offline or blocked, generation stops and shows an error; no unresearched roadmap is generated.')
s=s.replace('service.generate(goal, useInternetResearch)','service.generate(goal, true)')
s=s.replace('''status = if (count > 0) "Roadmap generated locally using $count verified web source(s)." else "Roadmap generated locally. No verified web results were available; local-knowledge fallback was used."''','''status = if (count > 0) "RESPONSE READY — generated locally using $count verified web source(s)." else "ERROR — no verified web sources; roadmap rejected."''')
s=s.replace("enabled = !busy", "enabled = true")
p.write_text(s)
print("Applied bundled-model auto-install, goal keyboard, startup self-test and mandatory research UI changes.")


# The UI source above is rewritten in this preparation step, so lifecycle fixes
# must be applied here (after that rewrite), not only in the earlier overlay step.
screen = Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s = screen.read_text()
old = "val engine = remember { runCatching { LocalAiEngine(context) }.getOrNull() }"
new = "val engine = remember { runCatching { LocalAiEngine.shared(context) }.getOrNull() }"
if s.count(old) != 1:
    raise SystemExit("Expected one screen-scoped engine construction; cannot safely apply shared engine fix.")
s = s.replace(old, new)
s = s.replace("import androidx.compose.runtime.DisposableEffect\n", "")
old = "    DisposableEffect(engine) { onDispose { engine?.close() } }"
if s.count(old) != 1:
    raise SystemExit("Expected screen disposal hook not found; refusing to leave native model lifecycle ambiguous.")
s = s.replace(old, "    // The native engine is application-scoped and remains loaded across tab changes.")
screen.write_text(s)

engine = Path("android-project/app/src/main/java/com/example/localai/LocalAiEngine.kt")
s = engine.read_text()
old = "            native.load(expectedModelFile.absolutePath, contextTokens, threads)"
new = "            if (!native.isLoaded) native.load(expectedModelFile.absolutePath, contextTokens, threads)"
if s.count(old) != 1:
    raise SystemExit("Expected one native load call in LocalAiEngine; cannot safely add idempotent loading.")
s = s.replace(old, new)
engine.write_text(s)

# Fail the build if the tab-lifecycle or editable-goal regression returns.
screen_text = screen.read_text()
if "LocalAiEngine.shared(context)" not in screen_text or "DisposableEffect(engine)" in screen_text:
    raise SystemExit("Application-scoped AI lifecycle verification failed.")
if "value = goal" not in screen_text or "enabled = true" not in screen_text:
    raise SystemExit("Goal editor must remain enabled while AI starts.")
if "service.generate(goal, true)" not in screen_text:
    raise SystemExit("Mandatory internet research must remain enabled for roadmap generation.")
print("Verified application-scoped AI lifecycle, persistent model load, editable goal input and mandatory web research.")


# Publish a higher Android version so an otherwise signature-compatible install
# is treated as an upgrade rather than a same-version reinstall.
gradle_file = Path("android-project/app/build.gradle.kts")
g = gradle_file.read_text()
import re
m = re.search(r"versionCode\s*=\s*(\d+)", g)
if not m:
    raise SystemExit("App versionCode was not found.")
if int(m.group(1)) < 2:
    g = g[:m.start(1)] + "2" + g[m.end(1):]
m = re.search(r'versionName\s*=\s*"([^"]+)"', g)
if not m:
    raise SystemExit("App versionName was not found.")
if m.group(1) == "1.1-local-ai":
    g = g[:m.start(1)] + "1.2-local-ai" + g[m.end(1):]
elif m.group(1) != "1.2-local-ai":
    raise SystemExit(f"Unexpected app versionName {m.group(1)!r}; inspect before bumping.")
gradle_file.write_text(g)
print("Android package upgrade version set to 2 (1.2-local-ai).")


# Provide a deliberate, confirmed path from generated phase quests into the
# existing Hunter habit/quest system. Saving does not complete quests or grant XP.
vm = Path("android-project/app/src/main/java/com/example/ui/viewmodel/HunterViewModel.kt")
v = vm.read_text()
if "fun saveGeneratedQuests(" not in v:
    marker = "    fun saveHabit(habit: Habit) {"
    method = """    fun saveGeneratedQuests(questNames: List<String>) {
        val safeNames = questNames.map { it.trim().take(120) }.filter { it.isNotBlank() }.distinct()
        if (safeNames.isEmpty()) return
        viewModelScope.launch(Dispatchers.IO) {
            var order = repository.getAllHabitsOnce().maxOfOrNull { it.orderIndex } ?: 0
            safeNames.forEach { questName ->
                order += 1
                repository.saveHabit(
                    Habit(
                        name = questName,
                        stat = "INT",
                        frequency = "daily",
                        xpPerCheck = 10,
                        isActive = true,
                        isReminderEnabled = false,
                        orderIndex = order
                    )
                )
            }
            HunterStatusWidgetProvider.requestUpdate(getApplication())
        }
    }

"""
    if v.count(marker) != 1:
        raise SystemExit("Could not safely locate HunterViewModel habit-save insertion point.")
    v = v.replace(marker, method + marker)
    vm.write_text(v)

screen = Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s = screen.read_text()
required_imports = [
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
    "import androidx.lifecycle.viewmodel.compose.viewModel",
    "import com.example.data.model.Habit",
    "import com.example.ui.viewmodel.HunterViewModel"
]
for imp in required_imports:
    if imp not in s:
        anchor = "import androidx.compose.material3.Button"
        if imp.startswith("import androidx.lifecycle"):
            anchor = "import androidx.compose.runtime.setValue"
        elif imp.startswith("import com.example"):
            anchor = "import com.example.localai.RoadmapService"
        if anchor not in s:
            raise SystemExit("Could not locate import anchor for confirmed quest import UI.")
        s = s.replace(anchor, anchor + "\n" + imp, 1)

if "val hunterViewModel: HunterViewModel = viewModel()" not in s:
    anchor = "    val scope = rememberCoroutineScope()"
    if s.count(anchor) != 1:
        raise SystemExit("Could not locate Hunter AI composable scope.")
    s = s.replace(anchor, anchor + "\n    val hunterViewModel: HunterViewModel = viewModel()", 1)
if "var roadmapImported by remember" not in s:
    anchor = "    var roadmap by remember { mutableStateOf<HunterRoadmap?>(null) }"
    if s.count(anchor) != 1:
        raise SystemExit("Could not locate roadmap state for quest import confirmation.")
    s = s.replace(anchor, anchor + "\n    var roadmapImported by remember { mutableStateOf(false) }\n    var showImportConfirmation by remember { mutableStateOf(false) }", 1)
s = s.replace("busy = true; roadmap = null", "busy = true; roadmap = null; roadmapImported = false; showImportConfirmation = false")
marker = '        Text("Safety: generated plans do not award XP, change rank, or complete quests. Progression remains controlled by Hunter System.", style = MaterialTheme.typography.bodySmall)'
insert = """        if (roadmap != null) {
            Button(
                onClick = { showImportConfirmation = true },
                enabled = !busy && !roadmapImported,
                modifier = Modifier.fillMaxWidth()
            ) { Text(if (roadmapImported) "PHASE QUESTS ADDED" else "ADD PHASE QUESTS TO HUNTER SYSTEM") }
        }
        if (showImportConfirmation) {
            val pendingRoadmap = roadmap
            if (pendingRoadmap != null) {
                AlertDialog(
                    onDismissRequest = { showImportConfirmation = false },
                    title = { Text("Add roadmap quests?") },
                    text = { Text("This will add ${pendingRoadmap.phases.size} active daily quests to your Hunter System. Nothing will be marked complete and no XP or rank will be awarded. Continue?") },
                    confirmButton = {
                        TextButton(onClick = {
                            val names = pendingRoadmap.phases.map { phase -> "${phase.title}: ${phase.quest}" }
                            hunterViewModel.saveGeneratedQuests(names)
                            roadmapImported = true
                            showImportConfirmation = false
                        }) { Text("CONFIRM ADD") }
                    },
                    dismissButton = {
                        TextButton(onClick = { showImportConfirmation = false }) { Text("CANCEL") }
                    }
                )
            }
        }
"""
if marker not in s:
    raise SystemExit("Could not locate safety text for confirmed quest import UI.")
if "ADD PHASE QUESTS TO HUNTER SYSTEM" not in s:
    s = s.replace(marker, insert + marker, 1)
screen.write_text(s)
print("Added explicit confirmation before importing AI phase quests into Hunter System.")


# Keep the editable goal field visible and scrollable above the on-screen keyboard.
screen = Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s = screen.read_text()
if "import androidx.compose.foundation.layout.imePadding" not in s:
    anchor = "import androidx.compose.foundation.layout.height"
    if anchor not in s:
        raise SystemExit("Could not locate Compose layout import anchor for IME support.")
    s = s.replace(anchor, anchor + "\\nimport androidx.compose.foundation.layout.imePadding", 1)
old = "Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp)"
new = "Modifier.fillMaxSize().imePadding().verticalScroll(rememberScrollState()).padding(16.dp)"
if old not in s:
    raise SystemExit("Could not locate scrollable Hunter AI content modifier for keyboard inset handling.")
s = s.replace(old, new, 1)
screen.write_text(s)
print("Applied IME-aware scrolling for the roadmap goal editor.")
