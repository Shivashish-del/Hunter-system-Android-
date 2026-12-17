package com.example.system

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.PackageManager
import android.os.Build
import com.example.MainActivity
import com.example.system.memory.LocalStateFile
import com.example.system.game.GameEngine
import kotlinx.coroutines.*
import java.time.LocalDate
import java.time.ZonedDateTime

object SystemReminder {
    private const val ID=7190
    fun schedule(c:Context,enabled:Boolean){
        val alarm=c.getSystemService(AlarmManager::class.java)
        val pending=PendingIntent.getBroadcast(c,ID,Intent(c,SystemReminderReceiver::class.java),PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        alarm.cancel(pending)
        if(enabled){
            val now=ZonedDateTime.now()
            var next=now.withHour(19).withMinute(0).withSecond(0).withNano(0)
            if(!next.isAfter(now))next=next.plusDays(1)
            alarm.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,next.toInstant().toEpochMilli(),pending)
        }
    }
    fun show(c:Context,text:String){
        if(Build.VERSION.SDK_INT>=33&&c.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)return
        val manager=c.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel("system_progress","Hunter progress",NotificationManager.IMPORTANCE_DEFAULT))
        val launch=PendingIntent.getActivity(c,ID,Intent(c,MainActivity::class.java),PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        manager.notify(ID,Notification.Builder(c,"system_progress").setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Hunter System").setContentText(text).setStyle(Notification.BigTextStyle().bigText(text)).setContentIntent(launch).setAutoCancel(true).build())
    }
}
class SystemReminderReceiver:BroadcastReceiver(){
    override fun onReceive(context:Context,intent:Intent){
        val result=goAsync()
        CoroutineScope(Dispatchers.IO).launch{
            try{
                val s=LocalStateFile(context).load()
                if(s.reminders){
                    if(intent.action!=Intent.ACTION_BOOT_COMPLETED&&intent.action!=Intent.ACTION_MY_PACKAGE_REPLACED){
                        val date=LocalDate.now()
                        if(s.days.none{it.date==date.toString()&&it.rest})SystemReminder.show(context,
                            if(date.dayOfWeek==java.time.DayOfWeek.SUNDAY)GameEngine.report(s,date) else "Your quests are ready. Rest is always allowed.")
                    }
                    SystemReminder.schedule(context,true)
                }
            }catch(_:Exception){/* A corrupt file never resets progress in a background receiver. */}
            finally{result.finish()}
        }
    }
}
