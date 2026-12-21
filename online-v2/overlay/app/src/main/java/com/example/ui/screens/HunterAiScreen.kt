package com.example.ui.screens

import android.Manifest
import android.content.Context
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.localai.CompactAi
import com.example.online.CloudAi
import com.example.online.HunterTimer
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray

private val HunterBackground = Color(0xFF080D16)
private val HunterPanel = Color(0xFF111B29)
private val HunterPanelRaised = Color(0xFF172536)
private val HunterCyan = Color(0xFF48E5E0)
private val HunterMuted = Color(0xFF91A5B8)
private val HunterText = Color(0xFFEAF4FA)

@Composable
fun HunterAiScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val focus = LocalFocusManager.current
    val prefs = remember(context) { context.getSharedPreferences("hunter_ai_history", Context.MODE_PRIVATE) }
    val messages = remember {
        mutableStateListOf<Pair<String, String>>().apply {
            runCatching {
                val saved = JSONArray(prefs.getString("messages", "[]") ?: "[]")
                for (i in 0 until minOf(saved.length(), 30)) {
                    val item = saved.optJSONObject(i) ?: continue
                    val role = item.optString("role")
                    val body = item.optString("body")
                    if ((role == "YOU" || role == "HUNTER AI" || role == "TIMER") && body.isNotBlank()) add(role to body.take(2000))
                }
            }
        }
    }
    var input by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var wifiOnly by remember { mutableStateOf(false) }
    var fastReplies by remember { mutableStateOf(true) }
    var timer by remember { mutableStateOf(HunterTimer.status(context)) }
    var gatewayStatus by remember { mutableStateOf("CHECKING") }
    val scroll = rememberScrollState()
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { }

    LaunchedEffect(messages.size) {
        val saved = JSONArray()
        messages.takeLast(30).filter { it.second != "Thinking..." }.forEach { (role, body) ->
            saved.put(org.json.JSONObject().put("role", role).put("body", body.take(2000)))
        }
        prefs.edit().putString("messages", saved.toString()).apply()
        scroll.animateScrollTo(scroll.maxValue)
    }
    LaunchedEffect(Unit) {
        while (true) { timer = HunterTimer.status(context); delay(1000L) }
    }
    LaunchedEffect(Unit) {
        while (true) {
            gatewayStatus = when {
                !CloudAi.isConfigured(context) -> "SETUP REQUIRED"
                CloudAi.health(context) -> "GATEWAY ONLINE"
                else -> "UNAVAILABLE"
            }
            delay(30_000L)
        }
    }

    fun submitPrompt() {
        val prompt = input.trim()
        if (prompt.isEmpty() || busy) return
        input = ""
        focus.clearFocus()
        val timerAction = runCatching { HunterTimer.command(context, prompt) }.getOrElse { "Timer action failed." }
        if (timerAction != null) {
            messages.add("TIMER" to timerAction)
            timer = HunterTimer.status(context)
            if (timerAction.startsWith("Timer started") && Build.VERSION.SDK_INT >= 33 &&
                context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED
            ) permission.launch(Manifest.permission.POST_NOTIFICATIONS)
            return
        }
        messages.add("YOU" to prompt)
        val history = messages.filter { it.first == "YOU" || it.first == "HUNTER AI" }.toList()
        val replyIndex = messages.size
        messages.add("HUNTER AI" to "Thinking...")
        busy = true
        scope.launch {
            try {
                val answer = CompactAi.chat(context, history, true, wifiOnly, fastReplies)
                messages[replyIndex] = "HUNTER AI" to answer
            } catch (e: CancellationException) {
                throw e
            } catch (e: Throwable) {
                messages[replyIndex] = "HUNTER AI" to (e.message ?: "Online AI is temporarily unavailable.")
            } finally {
                busy = false
            }
        }
    }

    val hunterColors = darkColorScheme(
        primary = HunterCyan,
        onPrimary = Color(0xFF062020),
        secondary = Color(0xFF9C8CFF),
        background = HunterBackground,
        surface = HunterPanel,
        surfaceVariant = HunterPanelRaised,
        onBackground = HunterText,
        onSurface = HunterText,
        onSurfaceVariant = HunterMuted
    )

    MaterialTheme(colorScheme = hunterColors) {
        Surface(Modifier.fillMaxSize(), color = HunterBackground) {
            Column(
                Modifier.fillMaxSize().imePadding().padding(horizontal = 16.dp, vertical = 12.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("HUNTER SYSTEM", color = HunterCyan, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.sp)
                        Text("Intelligence Core", color = HunterText, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                    }
                    Surface(color = Color(0xFF12352F), shape = CircleShape) {
                        Row(Modifier.padding(horizontal = 11.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
                            Box(Modifier.size(7.dp).background(HunterCyan, CircleShape))
                            Spacer(Modifier.width(7.dp))
                            Text(gatewayStatus, color = if (gatewayStatus == "GATEWAY ONLINE") HunterCyan else HunterMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = .5.sp)
                        }
                    }
                }

                Card(
                    Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(22.dp),
                    colors = CardDefaults.cardColors(containerColor = HunterPanel)
                ) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                        Text("YOUR NEXT EVOLUTION", color = HunterMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp)
                        Text("What do you want to achieve?", color = HunterText, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
                        Text(
                            "Set a goal. Hunter AI researches the topic and turns it into an actionable roadmap.",
                            color = HunterMuted,
                            fontSize = 13.sp
                        )
                        Surface(color = HunterPanelRaised, shape = RoundedCornerShape(12.dp)) {
                            Column(Modifier.fillMaxWidth().padding(11.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("ACTIVE TIMER", color = HunterCyan, fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                                Text(timer, color = HunterText, fontSize = 13.sp)
                            }
                        }
                    }
                }

                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("RESEARCH SETTINGS", color = HunterMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.3.sp, modifier = Modifier.weight(1f))
                    if (messages.isNotEmpty()) {
                        TextButton(onClick = { messages.clear(); prefs.edit().remove("messages").apply() }, enabled = !busy) {
                            Text("Clear chat", color = HunterCyan, fontSize = 12.sp)
                        }
                    }
                }

                Card(
                    Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = HunterPanel)
                ) {
                    Column(Modifier.padding(horizontal = 13.dp, vertical = 5.dp)) {
                        Text("LIVE WEB RESEARCH IS REQUIRED FOR EVERY ROADMAP.", color = HunterCyan, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        HorizontalDivider(color = Color(0xFF263748))
                        SettingToggle("Wi-Fi only", "Avoid mobile data for research", wifiOnly, !busy) { wifiOnly = it }
                    }
                }

                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("CONVERSATION", color = HunterMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.3.sp)
                    Spacer(Modifier.weight(1f))
                    Text("MESSAGES SENT TO CLOUD", color = HunterMuted, fontSize = 9.sp, letterSpacing = .5.sp)
                }

                Column(
                    Modifier.weight(1f).fillMaxWidth().verticalScroll(scroll),
                    verticalArrangement = Arrangement.spacedBy(9.dp)
                ) {
                    if (messages.isEmpty()) {
                        Card(
                            Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = HunterPanelRaised)
                        ) {
                            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                Text("✦  READY WHEN YOU ARE", color = HunterCyan, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                                Text("Tell me the skill, project, or goal you want to work toward.", color = HunterText, fontSize = 14.sp)
                                Text("Example: “I want to learn Android development from beginner to advanced.”", color = HunterMuted, fontSize = 12.sp)
                            }
                        }
                    }
                    messages.forEach { (role, body) ->
                        val isUser = role == "YOU"
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start) {
                            Card(
                                Modifier.fillMaxWidth(if (isUser) .88f else .96f),
                                shape = RoundedCornerShape(
                                    topStart = 17.dp, topEnd = 17.dp,
                                    bottomStart = if (isUser) 17.dp else 5.dp,
                                    bottomEnd = if (isUser) 5.dp else 17.dp
                                ),
                                colors = CardDefaults.cardColors(
                                    containerColor = if (isUser) Color(0xFF123B43) else HunterPanel
                                )
                            ) {
                                Column(Modifier.padding(horizontal = 14.dp, vertical = 11.dp)) {
                                    Text(
                                        when (role) { "YOU" -> "YOU"; "TIMER" -> "SYSTEM"; else -> "HUNTER AI" },
                                        color = if (isUser) HunterCyan else Color(0xFFB4A8FF),
                                        fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp
                                    )
                                    Spacer(Modifier.height(5.dp))
                                    Text(body, color = HunterText, fontSize = 14.sp, lineHeight = 20.sp)
                                }
                            }
                        }
                    }
                }

                Card(
                    Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(20.dp),
                    colors = CardDefaults.cardColors(containerColor = HunterPanelRaised)
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        OutlinedTextField(
                            value = input,
                            onValueChange = { input = it.take(600) },
                            modifier = Modifier.weight(1f),
                            placeholder = { Text("Describe your goal…", color = HunterMuted) },
                            enabled = !busy,
                            shape = RoundedCornerShape(14.dp),
                            minLines = 1,
                            maxLines = 3,
                            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                            keyboardActions = KeyboardActions(onSend = { submitPrompt() }),
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedTextColor = HunterText,
                                unfocusedTextColor = HunterText,
                                focusedBorderColor = HunterCyan,
                                unfocusedBorderColor = Color(0xFF34495B),
                                cursorColor = HunterCyan
                            )
                        )
                        Button(
                            onClick = { submitPrompt() },
                            enabled = !busy && input.isNotBlank(),
                            shape = RoundedCornerShape(14.dp),
                            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 16.dp)
                        ) {
                            Text(if (busy) "…" else "GO", fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SettingToggle(
    title: String,
    subtitle: String,
    checked: Boolean,
    enabled: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        Modifier.fillMaxWidth().padding(vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, color = HunterText, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = HunterMuted, fontSize = 10.sp)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange, enabled = enabled)
    }
}
