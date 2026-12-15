package com.example.ui.screens
import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.example.localai.CompactAi
import com.example.online.GoalAds
import com.example.online.HunterTimer
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@Composable
fun HunterAiScreen(){
    val context=LocalContext.current;val scope=rememberCoroutineScope()
    val messages=remember{mutableStateListOf<Pair<String,String>>()}
    var input by remember{mutableStateOf("")}
    var busy by remember{mutableStateOf(false)}
    var modelState by remember{mutableStateOf("Preparing local AI...")}
    var timer by remember{mutableStateOf(HunterTimer.status(context))}
    val permission=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()){}
    val scroll=rememberScrollState()
    LaunchedEffect(Unit){try{CompactAi.warm(context);modelState="Local AI ready"}catch(e:CancellationException){throw e}catch(e:Throwable){modelState="AI load failed: "+(e.message?:"unknown error")}}
    LaunchedEffect(Unit){while(true){timer=HunterTimer.status(context);delay(1000L)}}
    LaunchedEffect(messages.size){scroll.animateScrollTo(scroll.maxValue)}
    Column(Modifier.fillMaxSize().padding(16.dp),verticalArrangement=Arrangement.spacedBy(10.dp)){
        Text("HUNTER AI // LOCAL",style=MaterialTheme.typography.titleLarge)
        Text("Learn deeply. Build skills. Private, on-device AI.",style=MaterialTheme.typography.bodySmall)
        Text(modelState,style=MaterialTheme.typography.bodySmall)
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
            messages.forEach{(role,body)->Card(Modifier.fillMaxWidth()){Column(Modifier.padding(12.dp)){Text(role,style=MaterialTheme.typography.labelSmall);Spacer(Modifier.height(4.dp));Text(body)}}}
        }
        OutlinedTextField(value=input,onValueChange={input=it.take(600)},modifier=Modifier.fillMaxWidth(),label={Text("Ask Hunter AI")},enabled=!busy)
        Button(onClick={
            val prompt=input.trim()
            if(prompt.isNotEmpty()){
                input=""
                val action=runCatching{HunterTimer.command(context,prompt)}.getOrElse{"Timer action failed."}
                if(action!=null){
                    messages.add("TIMER" to action);timer=HunterTimer.status(context)
                    if(action.startsWith("Timer started")&&Build.VERSION.SDK_INT>=33&&context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=android.content.pm.PackageManager.PERMISSION_GRANTED)permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                }else{
                    messages.add("YOU" to prompt);busy=true
                    scope.launch{
                        try{
                            val answer=CompactAi.chat(context,messages.filter{it.first=="YOU"||it.first=="HUNTER AI"})
                            messages.add("HUNTER AI" to answer)
                        }catch(e:CancellationException){throw e}
                        catch(e:Throwable){messages.add("SYSTEM" to (e.message?:"Connection failed."))}
                        finally{busy=false}
                    }
                }
            }
        },modifier=Modifier.fillMaxWidth(),enabled=!busy&&input.isNotBlank()){Text(if(busy)"Thinking..." else "Send")}
        (context as? ComponentActivity)?.let{activity->TextButton(onClick={GoalAds.privacyOptions(activity)}){Text("Ad privacy options")}}
    }
}
