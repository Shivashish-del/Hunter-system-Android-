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


# Enforce long-term rank progression using distinct completed activity days.
rank_file = Path("android-project/app/src/main/java/com/example/data/model/RankTier.kt")
rank_file.write_text("""package com.example.data.model

import androidx.compose.ui.graphics.Color
import com.example.ui.theme.RankAColor
import com.example.ui.theme.RankBColor
import com.example.ui.theme.RankCColor
import com.example.ui.theme.RankDColor
import com.example.ui.theme.RankEColor
import com.example.ui.theme.RankNationalColor
import com.example.ui.theme.RankSColor

enum class RankTier(
    val rankCode: String,
    val title: String,
    val minLevel: Int,
    val maxLevel: Int,
    val color: Color,
    val martialFocus: String,
    val mobilityPhase: String,
    val description: String
) {
    E_RANK("E-Rank", "Awakened Initiate", 1, 10, RankEColor, "Boxing Fundamentals", "Phase 1: Isolation", "The foundation of power. Raw potential awaiting refinement."),
    D_RANK("D-Rank", "Novice Striker", 11, 20, RankDColor, "Basic Combinations", "Phase 2: Differentiation (Early)", "Discipline solidifies. Movements become deliberate and clean."),
    C_RANK("C-Rank", "Kinetic Adept", 21, 30, RankCColor, "Footwork Integration", "Phase 2: Differentiation (Late)", "Fluid motion unlocked. Agility and stability synchronize."),
    B_RANK("B-Rank", "Combat Specialist", 31, 40, RankBColor, "Power + Muay Thai Intro", "Phase 3: Partial Integration (Early)", "Destructive force without structural breakdown."),
    A_RANK("A-Rank", "Elite Vanguard", 41, 50, RankAColor, "Controlled Live Work", "Phase 3: Partial Integration (Late)", "Mastery under simulated pressure. Sharp, unflinching control."),
    S_RANK("S-Rank", "Monarch's Vanguard", 51, 70, RankSColor, "Adaptive Integration", "Phase 4: Full Integration (Early)", "Requires at least 548 distinct active days of sustained progression."),
    S_PLUS("S+", "Sovereign Monarch", 71, 90, RankSColor, "Advanced Adaptive Mastery", "Phase 4: Full Integration (Mastery)", "Requires S-Rank progression and Level 71. The S+ date starts the final ascension clock."),
    S_PLUS_PLUS("S++", "Eternal Monarch", 91, 110, RankSColor, "Transcendent Self-Mastery", "Phase 5: Transcendent Integration", "Requires at least 730 days after earning S+ and Level 91."),
    NATIONAL("National Level", "National Level Hunter", 111, 9999, RankNationalColor, "Self-Directed Mastery", "Phase 6: National Mastery", "Requires S++ progression and at least 1095 days after earning S+.")
    ;

    companion object {
        fun fromLevel(level: Int): RankTier = when (level) {
            in 1..10 -> E_RANK
            in 11..20 -> D_RANK
            in 21..30 -> C_RANK
            in 31..40 -> B_RANK
            in 41..50 -> A_RANK
            in 51..70 -> S_RANK
            in 71..90 -> S_PLUS
            in 91..110 -> S_PLUS_PLUS
            else -> NATIONAL
        }

        /** Rank gates use distinct dates with at least one completed quest, not XP alone. */
        fun fromProgress(level: Int, activeDays: Int, daysSinceSPlus: Long): RankTier {
            if (activeDays < 548) return fromLevel(level.coerceAtMost(50))
            return when {
                level >= 111 && daysSinceSPlus >= 1095L -> NATIONAL
                level >= 91 && daysSinceSPlus >= 730L -> S_PLUS_PLUS
                level >= 71 -> S_PLUS
                level >= 51 -> S_RANK
                else -> fromLevel(level)
            }
        }
    }
}
""")

vm = Path("android-project/app/src/main/java/com/example/ui/viewmodel/HunterViewModel.kt")
v = vm.read_text()
old = """        val level = (totalXp / 500) + 1
        val rank = RankTier.fromLevel(level)
        val xpInLevel = totalXp % 500"""
new = """        val level = (totalXp / 500) + 1
        val uniqueActiveDates = completedLogs.map { it.date }.toSet()
        val activeDays = uniqueActiveDates.size
        var sPlusEarnedDate = prefs.getString("s_plus_earned_date", null)
        if (level >= 71 && activeDays >= 548 && sPlusEarnedDate.isNullOrBlank()) {
            sPlusEarnedDate = todayDate
            prefs.edit().putString("s_plus_earned_date", todayDate).apply()
        }
        val daysSinceSPlus = sPlusEarnedDate?.let { startDate ->
            runCatching {
                val formatter = SimpleDateFormat("yyyy-MM-dd", Locale.US)
                val start = formatter.parse(startDate)?.time ?: return@runCatching 0L
                val end = formatter.parse(todayDate)?.time ?: return@runCatching 0L
                ((end - start) / 86_400_000L).coerceAtLeast(0L)
            }.getOrDefault(0L)
        } ?: 0L
        val rank = RankTier.fromProgress(level, activeDays, daysSinceSPlus)
        val xpInLevel = totalXp % 500"""
if v.count(old) != 1:
    raise SystemExit("Could not safely locate rank calculation for sustained progression gates.")
v = v.replace(old, new)
v = v.replace("        val uniqueActiveDates = completedLogs.map { it.date }.toSet()\n        val streakEval = StreakCalculator.computeStreaksWithFreezes(uniqueActiveDates, todayDate)",
              "        val streakEval = StreakCalculator.computeStreaksWithFreezes(uniqueActiveDates, todayDate)")
vm.write_text(v)

analytics = Path("android-project/app/src/main/java/com/example/trajectory/HunterAnalytics.kt")
a = analytics.read_text()
old_sig = """        level: Int,
        neuralEval: NeuralEfficacyEvaluation,"""
new_sig = """        level: Int,
        neuralEval: NeuralEfficacyEvaluation,
        rankTier: RankTier = RankTier.fromLevel(level),"""
if a.count(old_sig) != 1:
    raise SystemExit("Could not safely add actual rank tier to achievement evaluation.")
a = a.replace(old_sig, new_sig)
anchor = """        val resolvedStats: Map<StatType, Int> = if (statTotals.isNotEmpty()) {"""
if a.count(anchor) != 1:
    raise SystemExit("Could not locate achievement evaluation setup.")
a = a.replace(anchor, """        val sustainedActiveDays = completedLogs.map { it.date }.toSet().size
        val resolvedStats: Map<StatType, Int> = if (statTotals.isNotEmpty()) {""", 1)
a = a.replace('"rank_s" to 350,\n        "rank_national" to 600,',
              '"rank_s" to 350,\n        "rank_s_plus" to 700,\n        "rank_s_plus_plus" to 1200,\n        "rank_national" to 1800,')
old_s = '''                "rank_s", "${RankTier.S_RANK.rankCode} Ascension", "RANK UP · LV 51", TitleCategory.ASCENSION, "rank",
                "Reach Level 51 to unlock S-Rank Monarch's Vanguard.",
                level >= RankTier.S_RANK.minLevel, "LV. ${level.coerceAtMost(51)} / 51",
                TitleRewardType.CONFIDENCE, "S-Rank Sovereign Evening",
                "Celebrate crossing Level 51 with your highest-tier restorative treat, training highlight, or personal upgrade."
            ),
            title(
                "rank_national", "National Level Monarch", "NATIONAL · LV 71", TitleCategory.ASCENSION, "rank",
                "Reach Level 71 to attain National Level Hunter status.",
                level >= RankTier.NATIONAL.minLevel, "LV. ${level.coerceAtMost(71)} / 71",
                TitleRewardType.CONFIDENCE, "National Authority Celebration",
                "35,000+ XP forged through relentless action. Take a full celebration day—great food, nature, and pride."
            ),'''
new_s = '''                "rank_s", "${RankTier.S_RANK.rankCode} Ascension", "RANK UP · 548 ACTIVE DAYS", TitleCategory.ASCENSION, "rank",
                "Reach Level 51 and complete at least one quest on 548 distinct days to unlock S-Rank.",
                rankTier.ordinal >= RankTier.S_RANK.ordinal, "ACTIVE DAYS: ${sustainedActiveDays.coerceAtMost(548)} / 548",
                TitleRewardType.CONFIDENCE, "S-Rank Sovereign Evening",
                "Celebrate the sustained discipline required to reach S-Rank."
            ),
            title(
                "rank_s_plus", "S+ Sovereign Ascension", "S+ · LV 71", TitleCategory.ASCENSION, "rank",
                "Reach Level 71 after satisfying the 548-day sustained progression gate.",
                rankTier.ordinal >= RankTier.S_PLUS.ordinal, "LEVEL: ${level.coerceAtMost(71)} / 71",
                TitleRewardType.CONFIDENCE, "S+ Sovereign Celebration",
                "Celebrate earning S+ and beginning the two-year S++ progression period."
            ),
            title(
                "rank_s_plus_plus", "S++ Eternal Ascension", "S++ · 730 DAYS AFTER S+", TitleCategory.ASCENSION, "rank",
                "Reach Level 91 and sustain progression for at least 730 days after earning S+.",
                rankTier.ordinal >= RankTier.S_PLUS_PLUS.ordinal, "LEVEL: ${level.coerceAtMost(91)} / 91 · 730 DAYS AFTER S+",
                TitleRewardType.CONFIDENCE, "Eternal Monarch Celebration",
                "Celebrate the long-term consistency required to earn S++."
            ),
            title(
                "rank_national", "National Level Monarch", "NATIONAL · LV 111", TitleCategory.ASCENSION, "rank",
                "Reach Level 111 and continue sustained progression for at least 1095 days after S+.",
                rankTier == RankTier.NATIONAL, "LEVEL: ${level.coerceAtMost(111)} / 111 · 1095 DAYS AFTER S+",
                TitleRewardType.CONFIDENCE, "National Authority Celebration",
                "Celebrate the highest sustained progression tier."
            ),'''
if a.count(old_s) != 1:
    raise SystemExit("Could not safely replace legacy S/National achievement definitions.")
a = a.replace(old_s, new_s)
a = a.replace('"rank_national", "National Level Monarch", "NATIONAL · LV 71"', '"rank_national", "National Level Monarch", "NATIONAL · LV 111"')
analytics.write_text(a)

for rel, state_name in [
    ("android-project/app/src/main/java/com/example/ui/components/DiagnosticsAndTitlesPanel.kt", "hunterState"),
    ("android-project/app/src/main/java/com/example/ui/screens/StatusWindowScreen.kt", "state")
]:
    p = Path(rel)
    s = p.read_text()
    call = "            level = " + state_name + ".level,"
    if call not in s:
        raise SystemExit(f"Could not locate achievement call level argument in {rel}.")
    if "rankTier = " + state_name + ".rankTier," not in s:
        s = s.replace(call, call + chr(10) + "            rankTier = " + state_name + ".rankTier,", 1)
    p.write_text(s)

test_dir = Path("android-project/app/src/test/java/com/example/data/model")
test_dir.mkdir(parents=True, exist_ok=True)
test_file = test_dir / "RankTierProgressionTest.kt"
test_file.write_text("""package com.example.data.model

import org.junit.Assert.assertEquals
import org.junit.Test

class RankTierProgressionTest {
    @Test fun sRankRequires548DistinctActiveDays() {
        assertEquals(RankTier.A_RANK, RankTier.fromProgress(51, 547, 0))
        assertEquals(RankTier.S_RANK, RankTier.fromProgress(51, 548, 0))
    }

    @Test fun sPlusRequiresLevel71AndSustainedProgression() {
        assertEquals(RankTier.S_RANK, RankTier.fromProgress(70, 548, 0))
        assertEquals(RankTier.S_PLUS, RankTier.fromProgress(71, 548, 0))
    }

    @Test fun sPlusPlusRequires730DaysAfterSPlus() {
        assertEquals(RankTier.S_PLUS, RankTier.fromProgress(91, 900, 729))
        assertEquals(RankTier.S_PLUS_PLUS, RankTier.fromProgress(91, 1278, 730))
    }

    @Test fun nationalTierRequiresThreeYearsAfterSPlus() {
        assertEquals(RankTier.S_PLUS_PLUS, RankTier.fromProgress(111, 1600, 1094))
        assertEquals(RankTier.NATIONAL, RankTier.fromProgress(111, 1640, 1095))
    }
}
""")
print("Added sustained rank gates and unit tests: S at 548 active days; S++ at 730 days after S+.")


# Normalize the inserted IME import to a real source line (not a literal escape).
screen = Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s = screen.read_text()
bad = "import androidx.compose.foundation.layout.height" + chr(92) + "n" + "import androidx.compose.foundation.layout.imePadding"
good = "import androidx.compose.foundation.layout.height" + chr(10) + "import androidx.compose.foundation.layout.imePadding"
s = s.replace(bad, good)
if chr(92) + "nimport androidx.compose.foundation.layout.imePadding" in s:
    raise SystemExit("IME import still contains a literal newline escape.")
if "import androidx.compose.foundation.layout.imePadding" not in s:
    raise SystemExit("IME import was not added.")
screen.write_text(s)


# Preserve the earned S+ milestone date in the app's existing JSON backup/restore.
vm = Path("android-project/app/src/main/java/com/example/ui/viewmodel/HunterViewModel.kt")
v = vm.read_text()
if 'put("sPlusEarnedDate"' not in v:
    marker = '            put("hapticEnabled", _hapticEnabled.value)'
    if v.count(marker) != 1:
        raise SystemExit("Could not locate preferences JSON export insertion point.")
    v = v.replace(marker, marker + chr(10) + '            put("sPlusEarnedDate", prefs.getString("s_plus_earned_date", ""))', 1)
if 'p.has("sPlusEarnedDate")' not in v:
    marker = '            if (p.has("hunterName")) setHunterName(p.getString("hunterName"))'
    restore = '''            if (p.has("sPlusEarnedDate")) {
                val earnedDate = p.optString("sPlusEarnedDate", "")
                if (earnedDate.isNotBlank()) prefs.edit().putString("s_plus_earned_date", earnedDate).apply()
                else prefs.edit().remove("s_plus_earned_date").apply()
            }
'''
    if v.count(marker) != 1:
        raise SystemExit("Could not locate preferences JSON restore insertion point.")
    v = v.replace(marker, restore + marker, 1)
vm.write_text(v)
print("Included S+ earned date in existing JSON backup and restore.")


# Avoid hashing the entire 469 MB model on every process restart. The app-private
# model is checksum-verified during installation and accompanied by a marker.
engine = Path("android-project/app/src/main/java/com/example/localai/LocalAiEngine.kt")
e = engine.read_text()
start = e.find("            fun hash(file: File): String {")
end_marker = "            if (valid(target)) return@synchronized"
end = e.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("Could not safely locate full-model hash validation.")
end += len(end_marker)
replacement = """            val marker = File(target.parentFile, target.name + ".sha256")
            fun hash(file: File): String {
                val digest = MessageDigest.getInstance("SHA-256")
                file.inputStream().buffered().use { input ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) { val n = input.read(buffer); if (n < 0) break; digest.update(buffer, 0, n) }
                }
                return digest.digest().joinToString("") { "%02x".format(it) }
            }
            fun valid(file: File): Boolean {
                if (!file.isFile || file.length() < 450_000_000L) return false
                val headerOk = file.inputStream().use { input ->
                    val magic = ByteArray(4)
                    input.read(magic) == 4 && magic.contentEquals(byteArrayOf(0x47, 0x47, 0x55, 0x46))
                }
                if (!headerOk) return false
                if (marker.isFile && marker.readText().trim() == expected) return true
                val verified = hash(file) == expected
                if (verified) marker.writeText(expected)
                return verified
            }
            if (valid(target)) return@synchronized"""
e = e[:start] + replacement + e[end:]
old = 'check(digest.digest().joinToString("") { "%02x".format(it) } == expected && valid(temp))'
new = '''check(digest.digest().joinToString("") { "%02x".format(it) } == expected &&
                    temp.length() >= 450_000_000L && temp.inputStream().use { input ->
                        val magic = ByteArray(4)
                        input.read(magic) == 4 && magic.contentEquals(byteArrayOf(0x47, 0x47, 0x55, 0x46))
                    })'''
if e.count(old) != 1:
    raise SystemExit("Could not locate bundled model checksum validation for single-pass optimization.")
e = e.replace(old, new)
old = 'check(temp.renameTo(target)) { "Could not activate verified model." }'
new = old + chr(10) + '                marker.writeText(expected)'
if e.count(old) != 1:
    raise SystemExit("Could not locate verified model activation point.")
e = e.replace(old, new)
engine.write_text(e)
print("Model installation now hashes once and uses a private verification marker on later launches.")


# Update legacy progression/achievement tests for the expanded S -> S+ -> S++ ladder.
test = Path("android-project/app/src/test/java/com/example/ExampleRobolectricTest.kt")
t = test.read_text()
t = t.replace("// 35000 XP -> Level 71 (National Level)", "// 35000 XP -> Level 71 (S+ level threshold; time gate is tested separately)")
t = t.replace("assertEquals(RankTier.NATIONAL, RankTier.fromLevel(level71))", "assertEquals(RankTier.S_PLUS, RankTier.fromLevel(level71))")
test.write_text(t)

test = Path("android-project/app/src/test/java/com/example/HunterAnalyticsAndUpgradeUnitTest.kt")
t = test.read_text()
t = t.replace("assertEquals(75, midAchievements.size)", "assertEquals(77, midAchievements.size)")
t = t.replace("assertEquals(75, midAchievements.map { it.id }.distinct().size)", "assertEquals(77, midAchievements.map { it.id }.distinct().size)")
t = t.replace("assertEquals(14, midAchievements.count { it.category == TitleCategory.ASCENSION })", "assertEquals(16, midAchievements.count { it.category == TitleCategory.ASCENSION })")
t = t.replace('"All 75 titles should unlock at full Level 100 / Day 500 endgame"', '"All 77 titles should unlock at full Level 111 / Day 500 endgame"')
old = """            level = 100,
            neuralEval = endgameNeural,
            todayDate = "2026-11-20","""
new = """            level = 111,
            neuralEval = endgameNeural,
            rankTier = RankTier.NATIONAL,
            todayDate = "2026-11-20","""
if t.count(old) != 1:
    raise SystemExit("Could not locate endgame achievement test rank setup.")
t = t.replace(old, new)
test.write_text(t)
print("Updated existing rank and achievement tests for S+, S++ and National gates.")


# Make the UI accurately state that online research is mandatory for every roadmap.
screen = Path("android-project/app/src/main/java/com/example/ui/screens/HunterAiScreen.kt")
s = screen.read_text()
s = s.replace(
    "Offline-first local AI. No cloud AI, account, or API key is used. Optional web research is separate from on-device model inference.",
    "Local AI inference runs on-device. Internet research is required before every roadmap; no cloud AI or API key is used."
)
s = s.replace(
    'status = if (useInternetResearch) "Searching public web sources, then generating on-device…" else "Generating entirely offline on this device…"',
    'status = "Searching public web sources, then generating on-device…"'
)
if "Internet research is required before every roadmap" not in s:
    raise SystemExit("Mandatory research explanation was not applied to the Hunter AI screen.")
screen.write_text(s)
print("UI now clearly communicates mandatory online research and local inference.")


# The endgame test now supplies an explicit National rank, so import its enum.
test = Path("android-project/app/src/test/java/com/example/HunterAnalyticsAndUpgradeUnitTest.kt")
t = test.read_text()
if "import com.example.data.model.RankTier" not in t:
    anchor = "import com.example.data.model.RewardClaim"
    if t.count(anchor) != 1:
        raise SystemExit("Could not locate test import anchor for RankTier.")
    t = t.replace(anchor, anchor + chr(10) + "import com.example.data.model.RankTier", 1)
test.write_text(t)


# Keep endgame descriptions aligned with the new S+ / S++ ladder.
analytics = Path("android-project/app/src/main/java/com/example/trajectory/HunterAnalytics.kt")
a = analytics.read_text()
a = a.replace("Push past National Level to Level 85.", "Continue through S+ mastery toward S++ at Level 85.")
a = a.replace("RANK (E -> NATIONAL LV 71+ -> LV 100)", "RANK (E -> S -> S+ -> S++ -> NATIONAL)")
analytics.write_text(a)

test = Path("android-project/app/src/test/java/com/example/HunterAnalyticsAndUpgradeUnitTest.kt")
t = test.read_text().replace("Lv. 100, 500-day streak", "Lv. 111, 500-day streak")
test.write_text(t)


# Keep the physical-device smoke test aligned with bundled auto-install and shared inference.
device_test = Path("android-project/app/src/androidTest/java/com/example/localai/LocalAiDeviceSmokeTest.kt")
device_test.write_text("""package com.example.localai

import android.app.ActivityManager
import android.os.Debug
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Run on a physical ARM64 phone; this installs the bundled GGUF and tests real local inference. */
@RunWith(AndroidJUnit4::class)
class LocalAiDeviceSmokeTest {
    @Test fun bundledModelLoadsAndGeneratesFullyOffline() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val engine = LocalAiEngine.shared(context)
        try {
            engine.ensureBundledModel()
            val manager = context.getSystemService(ActivityManager::class.java)
            val info = ActivityManager.MemoryInfo()
            manager.getMemoryInfo(info)
            val profile = DeviceMemoryProfile.choose(info.totalMem, manager.memoryClass, manager.isLowRamDevice)
            engine.loadModel(profile.contextTokens, profile.threads)
            val answer = engine.chat("Reply with the single word READY.", 12, 0.1f)
            assertTrue("Model returned no output", answer.isNotBlank())
            android.util.Log.i("HunterDeviceTest", "RAM=${info.totalMem / 1048576}MiB context=${profile.contextTokens} threads=${profile.threads} pss=${Debug.getPss() / 1024}MiB")
        } finally { engine.close() }
    }
}
""")
print("Updated physical-device smoke test to use bundled model auto-install.")


# Require every accepted roadmap to cite at least one URL returned by real web research.
service = Path("android-project/app/src/main/java/com/example/localai/RoadmapService.kt")
s = service.read_text()
s = s.replace(
    "Include only exact VERIFIED URLs supplied below that informed the plan; otherwise return an empty sources array.",
    "Include at least one exact VERIFIED URL supplied below that informed the plan. Never invent or alter a URL."
)
s = s.replace(
    "Include only supplied verified URLs. Goal:",
    "Include at least one exact supplied verified URL. Never invent URLs. Goal:"
)
old = 'val sourceArray = json.optJSONArray("sources") ?: JSONArray()'
new = 'val sourceArray = json.optJSONArray("sources") ?: throw IllegalArgumentException("Verified source citations are missing.")'
if old not in s:
    raise SystemExit("Could not locate roadmap source parsing.")
s = s.replace(old, new)
old = '.filter { it in verifiedUrls }\n            .distinct().take(3)'
new = '.filter { it in verifiedUrls }\n            .distinct().take(3)\n        require(sources.isNotEmpty()) { "Roadmap must cite at least one verified web source. Please retry." }'
if old not in s:
    raise SystemExit("Could not locate verified source filtering.")
s = s.replace(old, new)
service.write_text(s)

test = Path("android-project/app/src/test/java/com/example/localai/RoadmapParserTest.kt")
t = test.read_text()
t = t.replace('"sources":[]}"""', '"sources":["https://verified.example/guide"]}"""', 1)
t = t.replace('RoadmapParser.parseResponse("Here is the plan:\\n$json\\nDone.", "Learn Kotlin")',
              'RoadmapParser.parseResponse("Here is the plan:\\n$json\\nDone.", "Learn Kotlin", setOf("https://verified.example/guide"))')
t = t.replace("assertTrue(result.sources.isEmpty())", 'assertEquals(listOf("https://verified.example/guide"), result.sources)')
if "fun rejectsRoadmapWithoutVerifiedSources()" not in t:
    marker = "    @Test(expected = RuntimeException::class)\n    fun rejectsMalformedJson()"
    new_test = """    @Test(expected = IllegalArgumentException::class)
    fun rejectsRoadmapWithoutVerifiedSources() {
        val raw = """ + '"""' + """{"summary":"x","phases":[
          {"title":"A","duration":"1d","steps":["one","two","three"],"quest":"q"},
          {"title":"B","duration":"1d","steps":["one","two","three"],"quest":"q"},
          {"title":"C","duration":"1d","steps":["one","two","three"],"quest":"q"}
        ],"sources":[]}""" + '"""' + """
        RoadmapParser.parseResponse(raw, "goal", setOf("https://verified.example/page"))
    }

"""
    if t.count(marker) != 1:
        raise SystemExit("Could not locate roadmap parser test insertion point.")
    t = t.replace(marker, new_test + marker, 1)
test.write_text(t)
print("Roadmap parser now rejects uncited output and tests verified source citations.")
