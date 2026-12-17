package com.example.system.memory

import android.content.Context
import android.util.AtomicFile
import com.example.system.game.HunterState
import java.io.File

/** No database. AtomicFile protects the last valid JSON during interrupted writes. */
class LocalStateFile(context: Context) {
    private val file=AtomicFile(File(context.filesDir,"hunter-system.json"))
    fun load(): HunterState = if(!file.baseFile.exists() && !File(file.baseFile.path+".bak").exists()) HunterState()
        else file.openRead().bufferedReader().use { StateCodec.decode(it.readText()) }
    fun save(state: HunterState) {
        val text=StateCodec.encode(state)
        StateCodec.decode(text)
        val stream=file.startWrite()
        try { stream.write(text.toByteArray(Charsets.UTF_8)); file.finishWrite(stream) }
        catch(e:Exception) { file.failWrite(stream); throw e }
    }
}
