package com.example.ui.screens

import android.Manifest
import android.content.Context
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import com.example.localai.CompactAi
import com.example.online.HunterTimer
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray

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
    var onlineResearch by remember { mutableStateOf(true) }
    var wifiOnly by remember { mutableStateOf(false) }
    var fastReplies by remember { mutableStateOf(true) }
    var timer by remember { mutableStateOf(HunterTimer.status(context)) }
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

    Column(Modifier.fillMaxSize().imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Hunter AI", style = MaterialTheme.typography.headlineSmall)
        Text("Cloud-powered reasoning with online research", style = MaterialTheme.typography.bodySmall)
        if (messages.isNotEmpty()) {
            TextButton(onClick = { messages.clear(); prefs.edit().remove("messages").apply() }, enabled = !busy) {
                Text("Clear local chat history")
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Live public research")
            Switch(checked = onlineResearch, onCheckedChange = { onlineResearch = it }, enabled = !busy)
        }
        if (onlineResearch) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Wi-Fi only")
                Switch(checked = wifiOnly, onCheckedChange = { wifiOnly = it }, enabled = !busy)
            }
            Text("Research sources are retrieved before roadmap generation. Source links are included with evidence.", style = MaterialTheme.typography.bodySmall)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Fast replies")
            Switch(checked = fastReplies, onCheckedChange = { fastReplies = it }, enabled = !busy)
        }
        Text("Cloud AI • no model download or import required", style = MaterialTheme.typography.bodySmall)
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(10.dp)) {
                Text(timer)
            }
        }
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(scroll), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (messages.isEmpty()) Text("Describe the goal you want to achieve. Hunter AI will research it and build a roadmap.")
            messages.forEach { (role, body) ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = if (role == "YOU") Arrangement.End else Arrangement.Start) {
                    Card(Modifier.fillMaxWidth(0.9f), colors = CardDefaults.cardColors(
                        containerColor = if (role == "YOU") MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant
                    )) {
                        Column(Modifier.padding(horizontal = 14.dp, vertical = 10.dp)) {
                            Text(if (role == "YOU") "You" else role, style = MaterialTheme.typography.labelSmall)
                            Spacer(Modifier.height(4.dp))
                            Text(body, style = MaterialTheme.typography.bodyLarge)
                        }
                    }
                }
            }
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
            OutlinedTextField(
                value = input,
                onValueChange = { input = it.take(600) },
                modifier = Modifier.weight(1f),
                placeholder = { Text("What do you want to achieve?") },
                enabled = !busy,
                singleLine = true,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                keyboardActions = KeyboardActions(onSend = { focus.clearFocus() })
            )
            Button(onClick = {
                val prompt = input.trim()
                if (prompt.isNotEmpty()) {
                    input = ""
                    val timerAction = runCatching { HunterTimer.command(context, prompt) }.getOrElse { "Timer action failed." }
                    if (timerAction != null) {
                        messages.add("TIMER" to timerAction)
                        timer = HunterTimer.status(context)
                        if (timerAction.startsWith("Timer started") && Build.VERSION.SDK_INT >= 33 &&
                            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED
                        ) permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                    } else {
                        messages.add("YOU" to prompt)
                        val history = messages.filter { it.first == "YOU" || it.first == "HUNTER AI" }.toList()
                        val replyIndex = messages.size
                        messages.add("HUNTER AI" to "Thinking...")
                        busy = true
                        scope.launch {
                            try {
                                val answer = CompactAi.chat(context, history, onlineResearch, wifiOnly, fastReplies)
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
                }
            }, enabled = !busy && input.isNotBlank()) { Text(if (busy) "…" else "↑") }
        }
    }
}
