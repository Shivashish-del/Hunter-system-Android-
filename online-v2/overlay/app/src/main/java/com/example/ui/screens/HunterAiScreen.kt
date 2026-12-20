package com.example.ui.screens
import android.Manifest
import android.content.Intent
import android.content.Context
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.layout.imePadding
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.example.system.SystemService
import com.example.system.ReplySource
import com.example.system.contract.SystemGoal
import com.example.system.model.CompactSystemModel
import kotlinx.coroutines.CoroutineScope
import com.example.localai.CompactAi
import com.example.localai.GemmaModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import com.example.online.GoalAds
import com.example.online.HunterTimer
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray

@Composable
fun HunterAiScreen(){
    val context=LocalContext.current;val scope=rememberCoroutineScope();val focusManager=LocalFocusManager.current
    val historyPrefs=remember(context){context.getSharedPreferences("hunter_ai_history",Context.MODE_PRIVATE)}
    val messages=remember{
        mutableStateListOf<Pair<String,String>>().apply{
            runCatching{
                val saved=JSONArray(historyPrefs.getString("messages","[]")?: "[]")
                for(i in 0 until minOf(saved.length(),30)){
                    val item=saved.optJSONObject(i)?:continue
                    val role=item.optString("role")
                    val body=item.optString("body")
                    if((role=="YOU"||role=="HUNTER AI"||role=="TIMER"||role=="SYSTEM")&&body.isNotBlank())
                        add(role to body.take(2000))
                }
            }
        }
    }
    var input by remember{mutableStateOf("")}
    var busy by remember{mutableStateOf(false)}
    var modelState by remember{mutableStateOf(if(GemmaModel.installed(context))"Preparing local model..." else if(GemmaModel.bundled(context))"Preparing Hunter AI..." else "Roadmaps ready. Install a model for chat.")}
    var downloading by remember{mutableStateOf(false)}
    var progress by remember{mutableStateOf(0)}
    var acceptTerms by remember{mutableStateOf(false)}
    var timer by remember{mutableStateOf(HunterTimer.status(context))}
    val permission=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()){}
    val pickModel=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()){uri->
        if(uri!=null){
            downloading=true;progress=0
            scope.launch{
                try{GemmaModel.importFile(context,uri){n->progress=n};CompactAi.warm(context);modelState=GemmaModel.label(context)+" ready"}
                catch(e:CancellationException){throw e}catch(e:Throwable){modelState=e.message?:"Model import failed"}finally{downloading=false}
            }
        }
    }
    val systemService=remember(context){SystemService(CompactSystemModel(context))}
    var systemMode by remember{mutableStateOf(false)}
    val aiPrefs=remember(context){context.getSharedPreferences("hunter_ai",Context.MODE_PRIVATE)}
    var onlineResearch by remember{mutableStateOf(aiPrefs.getBoolean("online_research",true))}
    var wifiOnly by remember{mutableStateOf(aiPrefs.getBoolean("wifi_only",false))}
    var fastReplies by remember{mutableStateOf(aiPrefs.getBoolean("fast_replies",true))}
    var systemGoal by remember{mutableStateOf(SystemGoal.STUDY)}
    DisposableEffect(Unit){onDispose{CoroutineScope(Dispatchers.IO).launch{CompactAi.release()}}}
    val scroll=rememberScrollState()
    var retry by remember{mutableStateOf(0)}
    LaunchedEffect(retry){
        if(GemmaModel.bundled(context)||GemmaModel.installed(context)){
            downloading=true
            try{
                if(GemmaModel.bundled(context))GemmaModel.installBundled(context){n->progress=n}
                CompactAi.warm(context);modelState=GemmaModel.label(context)+" ready"
            }catch(e:CancellationException){throw e}catch(e:Throwable){modelState="AI load failed: "+(e.message?:"unknown error")}
            finally{downloading=false}
        }
    }
    LaunchedEffect(Unit){while(true){timer=HunterTimer.status(context);delay(1000L)}}
    LaunchedEffect(messages.toList()){
        val saved=JSONArray()
        messages.takeLast(30).filter{it.second!="Thinking..."}.forEach{(role,body)->
            saved.put(org.json.JSONObject().put("role",role).put("body",body.take(2000)))
        }
        historyPrefs.edit().putString("messages",saved.toString()).apply()
        scroll.animateScrollTo(scroll.maxValue)
    }
    Column(Modifier.fillMaxSize().imePadding().padding(16.dp),verticalArrangement=Arrangement.spacedBy(10.dp)){
        Text("Hunter AI",style=MaterialTheme.typography.headlineSmall)
        Text("Your personal learning assistant",style=MaterialTheme.typography.bodySmall)
        if(messages.isNotEmpty()) TextButton(onClick={messages.clear();historyPrefs.edit().remove("messages").apply()},enabled=!busy){Text("Clear local chat history")}
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
            Text("System quests")
            Switch(checked=systemMode,onCheckedChange={systemMode=it},enabled=!busy)
        }
        if(!systemMode) Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
            Text("Public web lookup")
            Switch(checked=onlineResearch,onCheckedChange={onlineResearch=it;aiPrefs.edit().putBoolean("online_research",it).apply()},enabled=!busy)
        }
        if(onlineResearch&&!systemMode) Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
            Text("Wi-Fi only")
            Switch(checked=wifiOnly,onCheckedChange={wifiOnly=it;aiPrefs.edit().putBoolean("wifi_only",it).apply()},enabled=!busy)
        }
        if(onlineResearch&&!systemMode) Text("Research combines Wikipedia, Wikidata and OpenAlex; scholarly searches also consult Crossref. Abstracts and publication metadata are labelled separately, with trusted source links.",style=MaterialTheme.typography.bodySmall)
        if(!systemMode) Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
            Text("Fast replies")
            Switch(checked=fastReplies,onCheckedChange={fastReplies=it;aiPrefs.edit().putBoolean("fast_replies",it).apply()},enabled=!busy)
        }
        if(systemMode){
            Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){
                SystemGoal.values().forEach{goal->FilterChip(selected=systemGoal==goal,onClick={systemGoal=goal},label={Text(goal.label)},enabled=!busy)}
            }
            Text("Offline suggestions. Progress and rewards are not recorded in this preview.",style=MaterialTheme.typography.bodySmall)
        }
        Text(modelState,style=MaterialTheme.typography.bodySmall)
        if(GemmaModel.bundled(context)) Text(GemmaModel.label(context)+" • "+context.getString(com.example.R.string.hunter_model_license_name),style=MaterialTheme.typography.bodySmall)
        if(!GemmaModel.installed(context) || downloading || modelState.startsWith("AI load failed:")){
            if(downloading) Text("Installing model: "+progress+"%")
            else if(GemmaModel.bundled(context)) Button(onClick={retry++},enabled=!busy){Text("Retry AI initialization")}
            else Button(onClick={acceptTerms=true},enabled=!busy){Text((if(GemmaModel.importOnly(context))"Import local model (" else "Install local model (")+GemmaModel.sizeLabel(context)+")")}
        }
        if(acceptTerms) AlertDialog(onDismissRequest={acceptTerms=false},title={Text("Local model setup")},text={Column{
            Text((if(GemmaModel.importOnly(context))"Select the matching extracted GGUF from the model artifact. Import and chat work offline. " else "One-time internet download. Chat then runs locally. ")+GemmaModel.label(context)+" is provided under "+context.getString(com.example.R.string.hunter_model_license_name)+".")
            TextButton(onClick={context.startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(context.getString(com.example.R.string.hunter_model_license_url))))}){Text("Read model license")}
        }},confirmButton={TextButton(onClick={acceptTerms=false;if(GemmaModel.importOnly(context)){pickModel.launch(arrayOf("*/*"))}else{downloading=true;progress=0;scope.launch{
            try{GemmaModel.download(context){n->progress=n};CompactAi.warm(context);modelState=GemmaModel.label(context)+" ready"}
            catch(e:CancellationException){throw e}catch(e:Throwable){modelState=e.message?:"Installation failed"}finally{downloading=false}
        }}}){Text(if(GemmaModel.importOnly(context))"Agree and select GGUF" else "Agree and download")}},dismissButton={TextButton(onClick={acceptTerms=false}){Text("Cancel")}})
        Card(Modifier.fillMaxWidth()){
            Column(Modifier.padding(10.dp)){
                Text(timer)
                if(Build.VERSION.SDK_INT>=31&&!HunterTimer.exactAvailable(context)){
                    TextButton(onClick={runCatching{context.startActivity(Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM,Uri.parse("package:"+context.packageName)))}}){Text("Enable precise timer alerts")}
                }
            }
        }
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(scroll),verticalArrangement=Arrangement.spacedBy(8.dp)){
            if(messages.isEmpty())Text("Ask how to master a skill, or say: Set a 25-minute study timer.")
            messages.forEach{(role,body)->
                Row(Modifier.fillMaxWidth(),horizontalArrangement=if(role=="YOU")Arrangement.End else Arrangement.Start){
                    Card(
                        Modifier.fillMaxWidth(0.88f),
                        colors=CardDefaults.cardColors(containerColor=if(role=="YOU")MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant)
                    ){
                        Column(Modifier.padding(horizontal=14.dp,vertical=10.dp)){
                            Text(if(role=="YOU")"You" else role,style=MaterialTheme.typography.labelSmall,color=MaterialTheme.colorScheme.onSurfaceVariant)
                            Spacer(Modifier.height(4.dp))
                            Text(body,style=MaterialTheme.typography.bodyLarge)
                        }
                    }
                }
            }
        }
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(8.dp),verticalAlignment=androidx.compose.ui.Alignment.CenterVertically){
            OutlinedTextField(value=input,onValueChange={input=it.take(600)},modifier=Modifier.weight(1f),placeholder={Text("Message Hunter AI")},enabled=!busy,singleLine=true,keyboardOptions=KeyboardOptions(imeAction=ImeAction.Send),keyboardActions=KeyboardActions(onSend={focusManager.clearFocus()}))
            Button(onClick={
            val prompt=input.trim()
            if(prompt.isNotEmpty()){
                input=""
                val action=if(systemMode)null else runCatching{HunterTimer.command(context,prompt)}.getOrElse{"Timer action failed."}
                if(action!=null){
                    messages.add("TIMER" to action);timer=HunterTimer.status(context)
                    if(action.startsWith("Timer started")&&Build.VERSION.SDK_INT>=33&&context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=android.content.pm.PackageManager.PERMISSION_GRANTED)permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                }else{
                    messages.add("YOU" to prompt);busy=true
                    val history=messages.filter{it.first=="YOU"||it.first=="HUNTER AI"}.toList()
                    val replyIndex=if(systemMode)-1 else messages.size
                    if(replyIndex>=0)messages.add("HUNTER AI" to "Thinking...")
                    scope.launch{
                        val started=android.os.SystemClock.elapsedRealtime()
                        val firstText=java.util.concurrent.atomic.AtomicLong(0)
                        val streaming=java.util.concurrent.atomic.AtomicBoolean(true)
                        val handler=android.os.Handler(android.os.Looper.getMainLooper())
                        try{
                            if(systemMode){
                                val result=systemService.suggest(systemGoal,prompt)
                                val notice=if(result.source==ReplySource.FALLBACK) "Offline fallback suggestion.\n" else ""
                                messages.add("SYSTEM" to (notice+result.reply.display()))
                            }else{
                                val answer=CompactAi.chat(context,history,onlineResearch,wifiOnly,fastReplies){partial->
                                    if(partial.isNotBlank()){
                                        firstText.compareAndSet(0,android.os.SystemClock.elapsedRealtime()-started)
                                        handler.post{if(streaming.get()&&replyIndex<messages.size)messages[replyIndex]="HUNTER AI" to partial}
                                    }
                                }
                                streaming.set(false)
                                messages[replyIndex]="HUNTER AI" to answer
                                val total=(android.os.SystemClock.elapsedRealtime()-started)/1000
                                val first=firstText.get()/1000
                                modelState=if(firstText.get()>0)GemmaModel.label(context)+" ready • first text "+first+"s • full "+total+"s"
                                           else "Hunter AI • reply "+total+"s"
                            }
                        }catch(e:CancellationException){streaming.set(false);throw e}
                        catch(e:Throwable){
                            streaming.set(false)
                            if(replyIndex>=0&&replyIndex<messages.size)messages[replyIndex]="SYSTEM" to (e.message?:"Local inference failed.")
                            else messages.add("SYSTEM" to (e.message?:"Local inference failed."))
                        }
                        finally{streaming.set(false);busy=false}
                    }
                }
            }
            },enabled=!busy&&!downloading&&input.isNotBlank()){Text(if(busy)"…" else "↑")}
        }
        (context as? ComponentActivity)?.let{activity->TextButton(onClick={GoalAds.privacyOptions(activity)}){Text("Ad privacy options")}}
    }
}

