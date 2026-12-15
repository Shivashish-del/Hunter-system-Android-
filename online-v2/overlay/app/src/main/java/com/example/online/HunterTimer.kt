package com.example.online
import android.Manifest
import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.SystemClock
import android.provider.Settings
import com.example.MainActivity
import java.util.Locale

object HunterTimer {
    private const val CHANNEL="hunter_timer"
    private const val ID=7142
    private fun prefs(c:Context)=c.getSharedPreferences("hunter_timer_v2",Context.MODE_PRIVATE)
    private fun alarm(c:Context)=c.getSystemService(AlarmManager::class.java)!!
    private fun pending(c:Context)=PendingIntent.getBroadcast(c,ID,Intent(c,HunterTimerReceiver::class.java),PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    private fun now()=SystemClock.elapsedRealtime()
    private fun boot(c:Context)=Settings.Global.getInt(c.contentResolver,Settings.Global.BOOT_COUNT,-1)
    private fun valid(c:Context)=prefs(c).getInt("boot",-2)==boot(c)
    private fun deadline(c:Context)=if(valid(c))prefs(c).getLong("deadline",0L) else 0L
    private fun paused(c:Context)=if(valid(c))prefs(c).getLong("paused",0L) else 0L
    private fun remaining(c:Context)=(deadline(c)-now()).coerceAtLeast(0L)
    fun exactAvailable(c:Context)=Build.VERSION.SDK_INT<31 || alarm(c).canScheduleExactAlarms()
    private fun schedule(c:Context,duration:Long){
        val end=now()+duration;val a=alarm(c)
        prefs(c).edit().putInt("boot",boot(c)).putLong("deadline",end).putLong("paused",0L).apply()
        try {
            if(exactAvailable(c))a.setExactAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP,end,pending(c))
            else a.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP,end,pending(c))
        }catch(_:SecurityException){a.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP,end,pending(c))}
    }
    private fun fmt(ms:Long):String{
        val s=(ms+999L)/1000L
        return String.format(Locale.US,"%02d:%02d:%02d",s/3600L,(s/60L)%60L,s%60L)
    }
    fun status(c:Context)=when{
        paused(c)>0L->"Timer paused: "+fmt(paused(c))
        remaining(c)>0L->"Timer running: "+fmt(remaining(c))
        else->"No active timer"
    }
    private val start=Regex("""^(?:please\s+)?(?:set|start)\s+(?:a\s+)?(?:timer\s+(?:for\s+)?)?(\d{1,5})\s*[- ]?\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)(?:\s+(?:(?:study|focus|workout)\s+)?timer)?$""",RegexOption.IGNORE_CASE)
    fun command(c:Context,raw:String):String? {
        val t=raw.trim().lowercase(Locale.ROOT).removeSuffix(".").removeSuffix("!")
        val match=start.matchEntire(t)
        if(match!=null){
            val ms=match.groupValues[1].toLong()*when(match.groupValues[2].first()){'h'->3600000L;'m'->60000L;else->1000L}
            if(ms !in 1000L..86400000L)return "Choose a timer between 1 second and 24 hours."
            if(remaining(c)>0L||paused(c)>0L)return "A timer already exists. Cancel it first."
            schedule(c,ms)
            return "Timer started: "+fmt(ms)+"."+(if(exactAvailable(c))"" else " Android may delay the alert; enable precise alarms.")
        }
        return when(t){
            "pause timer","pause the timer","pause my timer"->{
                val left=remaining(c)
                if(left<=0)"No running timer." else {alarm(c).cancel(pending(c));prefs(c).edit().putLong("deadline",0L).putLong("paused",left).apply();"Timer paused: "+fmt(left)}
            }
            "resume timer","resume the timer","resume my timer"->{val left=paused(c);if(left<=0)"No paused timer." else{schedule(c,left);"Timer resumed: "+fmt(left)}}
            "cancel timer","cancel the timer","cancel my timer","stop timer","stop the timer"->{alarm(c).cancel(pending(c));prefs(c).edit().clear().apply();"Timer cancelled."}
            "timer status","check timer","how much time is left","how much time is left?"->status(c)
            else->null
        }
    }
    fun finish(c:Context){
        val end=deadline(c);if(end==0L||end>now()||paused(c)>0L)return
        prefs(c).edit().clear().apply()
        if(Build.VERSION.SDK_INT>=33&&c.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)return
        val manager=c.getSystemService(NotificationManager::class.java)!!
        if(Build.VERSION.SDK_INT>=26)manager.createNotificationChannel(NotificationChannel(CHANNEL,"Hunter timers",NotificationManager.IMPORTANCE_HIGH))
        val launch=PendingIntent.getActivity(c,ID,Intent(c,MainActivity::class.java),PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        @Suppress("DEPRECATION")
        val builder=if(Build.VERSION.SDK_INT>=26)Notification.Builder(c,CHANNEL) else Notification.Builder(c)
        manager.notify(ID,builder.setSmallIcon(android.R.drawable.ic_lock_idle_alarm).setContentTitle("Hunter timer complete").setContentText("Your timer has finished.").setAutoCancel(true).setContentIntent(launch).build())
    }
}
class HunterTimerReceiver:BroadcastReceiver(){override fun onReceive(context:Context,intent:Intent){HunterTimer.finish(context)}}
