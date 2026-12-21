package com.example.system

import android.Manifest
import android.os.Build
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.example.online.GoalAds
import com.example.system.game.*
import com.example.system.memory.*
import com.example.system.contract.SystemGoal
import com.example.system.model.CompactSystemModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.CancellationException
import java.time.LocalDate

@Composable
fun HunterSystemScreen() {
    val context=LocalContext.current
    val scope=rememberCoroutineScope()
    val store=remember(context){LocalStateFile(context.applicationContext)}
    val service=remember(context){SystemService(CompactSystemModel(context))}
    var state by remember{mutableStateOf<HunterState?>(null)}
    var busy by remember{mutableStateOf(false)}
    var message by remember{mutableStateOf("Loading local progress…")}
    var date by remember{mutableStateOf(LocalDate.now())}
    var profileName by remember{mutableStateOf("")}
    var pendingImport by remember{mutableStateOf<HunterState?>(null)}
    val permission=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()){ granted ->
        if(!granted)message="Notifications are disabled in Android settings."
    }
    fun update(change:(HunterState)->HunterState) {
        val before=state ?: return
        if(busy)return
        busy=true
        scope.launch {
            try {
                val next=change(before)
                withContext(Dispatchers.IO){store.save(next)}
                state=next; message="Progress saved on this device."
                if(next.goals.size>before.goals.size)GoalAds.onNewGoalSaved()
                SystemReminder.schedule(context,next.reminders)
            } catch(e:CancellationException){throw e}
            catch(_:Exception){message="Could not save. Your previous progress is retained."}
            finally{busy=false}
        }
    }
    val export=rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")){uri->
        val snapshot=state
        if(uri!=null && snapshot!=null)scope.launch{
            try{
                withContext(Dispatchers.IO){context.contentResolver.openOutputStream(uri,"wt")!!.bufferedWriter().use{it.write(StateCodec.encode(snapshot))}}
                message="Backup exported. Keep it private; it contains your progress."
            }catch(_:Exception){message="Backup export failed."}
        }
    }
    val importBackup=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()){uri->
        if(uri!=null)scope.launch{
            try{
                pendingImport=withContext(Dispatchers.IO){
                    val text=context.contentResolver.openInputStream(uri)!!.bufferedReader().use{reader->
                        val buffer=CharArray(8_000_001); var count=0
                        while(count<buffer.size){val n=reader.read(buffer,count,buffer.size-count);if(n<0)break;count+=n}
                        require(count<=8_000_000);String(buffer,0,count)
                    }
                    StateCodec.decode(text)
                }
            }catch(_:Exception){message="Invalid or oversized backup. Nothing changed."}
        }
    }
    LaunchedEffect(Unit){
        try{
            val loaded=withContext(Dispatchers.IO){GameEngine.today(store.load(),LocalDate.now()).also{store.save(it)}}
            state=loaded;profileName=loaded.name;message="SYSTEM ONLINE // Local progress saved"
        }catch(e:CancellationException){throw e}catch(_:Exception){message="Progress file could not be read. Restore a backup; the file has not been reset."}
    }
    LaunchedEffect(Unit){while(true){delay(30000);date=LocalDate.now()}}
    LaunchedEffect(date,busy){if(state!=null&&!busy&&state!!.days.none{it.date==date.toString()})update{GameEngine.today(it,date)}}
    if(pendingImport!=null)AlertDialog(onDismissRequest={pendingImport=null},title={Text("Restore backup?")},
        text={Text("This replaces the current System progress. Export a backup first if you want to keep it.")},
        confirmButton={TextButton(onClick={
            val restored=pendingImport!!;pendingImport=null;busy=true
            scope.launch{try{val next=GameEngine.today(restored,date);withContext(Dispatchers.IO){store.save(next)};state=next;profileName=next.name;message="Backup restored.";SystemReminder.schedule(context,next.reminders)}
                catch(_:Exception){message="Restore failed. Previous progress retained."}finally{busy=false}}
        },enabled=!busy){Text("Restore")}},dismissButton={TextButton(onClick={pendingImport=null}){Text("Cancel")}})
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),verticalArrangement=Arrangement.spacedBy(10.dp)){
        Text("HUNTER SYSTEM",style=MaterialTheme.typography.headlineMedium)
        Text(message)
        val s=state
        if(s!=null){
            Text("${s.name} // LEVEL ${GameEngine.level(s)} // RANK ${GameEngine.rank(s)}",style=MaterialTheme.typography.titleLarge)
            Text("${GameEngine.totalXp(s)} XP • ${GameEngine.balance(s)} coins • ${GameEngine.streak(s,date)} active-day streak")
            Text("Stats (practice minutes): "+GameEngine.stats(s).entries.joinToString { "${it.key}: ${it.value}" })
            Text("Titles: "+GameEngine.titles(s).ifEmpty{listOf("None yet")}.joinToString())
            Text("Rest days preserve your streak. Missed quests award no XP or coins; earned progress is never removed.")
            Button(onClick={update{GameEngine.rest(it,date)}},enabled=!busy){Text("Take a rest day")}
            GameEngine.active(s,date).forEach{q->
                Card(Modifier.fillMaxWidth()){Column(Modifier.padding(12.dp)){
                    Text(GameEngine.description(q));Text("${GameEngine.xp(q)} XP • ${GameEngine.coins(q)} coins")
                    if(q.period=="boss")Text("Unlock completion by finishing three daily quests this week.")
                    Button(onClick={update{GameEngine.finish(it,q.id,date)}},enabled=!busy&&!q.done){Text(if(q.done)"Completed" else "Mark complete")}
                }}
            }
            Button(onClick={busy=true;scope.launch{
                try{
                    val goal=when(s.goals.first()){ "coding"->SystemGoal.CODING; "wellbeing"->SystemGoal.WELLBEING; else->SystemGoal.STUDY }
                    val result=service.suggest(goal,GameEngine.memory(s,date))
                    message=(if(result.source==ReplySource.FALLBACK)"Fallback // " else "")+result.reply.display()
                }catch(e:CancellationException){throw e}finally{busy=false}
            }},enabled=!busy){Text("Ask Hunter AI for a suggestion")}
            Text(GameEngine.report(s,date))
            Text("SKILL TREE // Focus • Research • Execution",style=MaterialTheme.typography.titleMedium)
            GameEngine.skillCosts.forEach{(name,cost)->
                val requirements=GameEngine.skillPrerequisites[name].orEmpty()
                val unlocked=name in s.skills
                val ready=requirements.all { it in s.skills }
                TextButton(onClick={update{GameEngine.buy(it,name,true)}},enabled=!busy&&!unlocked&&ready&&GameEngine.balance(s)>=cost){
                    Text("$name • $cost coins"+(if(unlocked)" • unlocked" else if(!ready)" • requires ${requirements.joinToString()}" else if(GameEngine.balance(s)<cost)" • need more coins" else ""))
                }
            }
            Text("INVENTORY // Cosmetic rewards",style=MaterialTheme.typography.titleMedium)
            GameEngine.itemCosts.forEach{(name,cost)->TextButton(onClick={update{GameEngine.buy(it,name,false)}},enabled=!busy&&name !in s.inventory){Text("$name • $cost coins"+(if(name in s.inventory)" • owned" else ""))}}
            OutlinedTextField(value=profileName,onValueChange={profileName=it.take(40)},label={Text("Hunter name")})
            Button(onClick={update{it.copy(name=profileName.trim())}},enabled=!busy&&profileName.isNotBlank()){Text("Save name")}
            Row(verticalAlignment=Alignment.CenterVertically){
                Text("Goals for future days",modifier=Modifier.weight(1f))
                TextButton(onClick={(context as? ComponentActivity)?.let{GoalAds.privacyOptions(it)}}){Text("Ad privacy")}
            }
            GameEngine.goals.forEach{goal->Row{
                Checkbox(checked=goal in s.goals,onCheckedChange={on->update{val next=if(on)it.goals+goal else it.goals-goal;if(next.isEmpty())it else it.copy(goals=next)}},enabled=!busy)
                Text(goal)
            }}
            Row{
                Checkbox(checked=s.reminders,onCheckedChange={on->update{it.copy(reminders=on)};if(on&&Build.VERSION.SDK_INT>=33)permission.launch(Manifest.permission.POST_NOTIFICATIONS)},enabled=!busy)
                Text("Daily reminder around 7 PM")
            }
            Button(onClick={export.launch("hunter-backup-$date.json")},enabled=!busy){Text("Export backup")}
        }
        Button(onClick={importBackup.launch(arrayOf("application/json"))},enabled=!busy){Text("Restore backup")}
    }
}
