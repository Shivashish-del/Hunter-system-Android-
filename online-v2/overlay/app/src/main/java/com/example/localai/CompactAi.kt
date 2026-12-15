package com.example.localai
import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.File
import java.security.MessageDigest
import java.util.Locale

object CompactAi {
    const val MODEL = "SmolLM2-135M-Instruct-Q4_K_M.gguf"
    private const val HASH = "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"
    private val mutex=Mutex()
    private var native:NativeLlama?=null
    private fun hash(file:File):String{
        val digest=MessageDigest.getInstance("SHA-256")
        file.inputStream().buffered().use { input ->
            val buffer=ByteArray(1024*1024)
            while(true){val n=input.read(buffer);if(n<0)break;digest.update(buffer,0,n)}
        }
        return digest.digest().joinToString(""){String.format(Locale.US,"%02x",it.toInt() and 255)}
    }
    private fun load(context:Context):NativeLlama{
        native?.let{return it}
        val dir=File(context.filesDir,"models")
        check(dir.isDirectory||dir.mkdirs()){"Model directory unavailable."}
        val target=File(dir,MODEL)
        if(!target.isFile||hash(target)!=HASH){
            val tmp=File(dir,MODEL+".partial")
            try {
                context.assets.open(MODEL).use{input->tmp.outputStream().buffered().use{out->input.copyTo(out,1024*1024)}}
                check(hash(tmp)==HASH){"Model verification failed."}
                if(target.exists())check(target.delete())
                check(tmp.renameTo(target)){"Could not install model."}
            } finally {tmp.delete()}
        }
        val engine=NativeLlama()
        try{engine.load(target.absolutePath,1024,(Runtime.getRuntime().availableProcessors()/2).coerceIn(2,3));native=engine;return engine}
        catch(e:Throwable){engine.close();throw e}
    }
    suspend fun warm(context:Context)=withContext(Dispatchers.IO){mutex.withLock{load(context.applicationContext);Unit}}
    suspend fun chat(context:Context,messages:List<Pair<String,String>>):String=withContext(Dispatchers.Default){
        val question=messages.lastOrNull{it.first=="YOU"}?.second.orEmpty()
        LocalSafety.gate(question)?.let{return@withContext it}
        val previous=messages.filter{it.first=="YOU"}.dropLast(1).lastOrNull()?.second
        if(AutomaticRoadmaps.isGoal(question) && previous!=null && question.trim().matches(Regex("(?i)^(?:give me (?:a |the )?)?(?:road\\s*map|steps|study plan)[.!?]?$"))) LocalSafety.gate(previous)?.let{return@withContext it}
        AutomaticRoadmaps.answer(question,previous)?.let{return@withContext it}
        if(question.length>600)return@withContext "Please ask a shorter question, up to 600 characters."
        mutex.withLock{
            val engine=load(context.applicationContext)
            val prompt="<|im_start|>system\nYou are Hunter AI, a study coach. Answer the exact question in plain English. Give specific steps and an example. Avoid repeated words and vague filler. Be honest if unsure. Refuse harmful actions. Teach safe learning.<|im_end|>\n<|im_start|>user\n"+question+"<|im_end|>\n<|im_start|>assistant\n"
            val first=LocalSafety.safeOutput(engine.generate(prompt,160,0.65f))
            if(!AnswerQuality.repetitive(first))return@withLock first
            val retry="<|im_start|>system\nAnswer clearly in three short points. Do not repeat phrases. Admit uncertainty. Never help harmful actions.<|im_end|>\n<|im_start|>user\n"+question+"<|im_end|>\n<|im_start|>assistant\n"
            val second=LocalSafety.safeOutput(engine.generate(retry,96,0.8f))
            if(AnswerQuality.repetitive(second))AnswerQuality.fallback else second
        }
    }
    suspend fun release()=withContext(Dispatchers.IO){mutex.withLock{native?.close();native=null}}
}
