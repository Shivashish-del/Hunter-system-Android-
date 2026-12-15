package com.example.localai

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

object CompactAi {
    private val mutex=Mutex()
    private var native:NativeLlama?=null
    private suspend fun load(context:Context):NativeLlama{
        native?.let{return it}
        val model=GemmaModel.checkedFile(context)
        val engine=NativeLlama()
        try {
            engine.load(model.absolutePath,1024,(Runtime.getRuntime().availableProcessors()/2).coerceIn(2,3))
            native=engine
            return engine
        } catch(e:Throwable){engine.close();throw e}
    }
    suspend fun warm(context:Context)=withContext(Dispatchers.IO){mutex.withLock{load(context.applicationContext);Unit}}
    private fun prompt(question:String,retry:Boolean):String {
        val guidance=if(retry)"Answer in three concrete points. Avoid repeating phrases. Refuse harmful requests." else
            "You are Hunter AI, a learning coach. Answer the exact question directly. Give specific steps and an example when helpful. Teach understanding, not shortcuts. Be concise, avoid repetition, admit uncertainty and refuse harmful actions. Do not claim to perform actions."
        // llama.cpp tokenizer adds BOS. Gemma has user/model turns, not ChatML.
        return "<start_of_turn>user\n"+guidance+"\n\nQuestion: "+question+"<end_of_turn>\n<start_of_turn>model\n"
    }
    private fun clean(raw:String)=LocalSafety.safeOutput(raw.substringBefore("<end_of_turn>").substringBefore("<start_of_turn>"))
    suspend fun chat(context:Context,messages:List<Pair<String,String>>):String=withContext(Dispatchers.Default){
        val question=messages.lastOrNull{it.first=="YOU"}?.second.orEmpty().trim()
        LocalSafety.gate(question)?.let{return@withContext it}
        if(question.contains('<')||question.contains('>'))return@withContext "Please use a plain-text learning question."
        val previous=messages.filter{it.first=="YOU"}.dropLast(1).lastOrNull()?.second
        if(question.trim().matches(Regex("(?i)^(?:give me (?:a |the )?)?(?:road\\s*map|steps|study plan)[.!?]?$"))&&previous!=null){
            LocalSafety.gate(previous)?.let{return@withContext it}
        }
        AutomaticRoadmaps.answer(question,previous)?.let{return@withContext it}
        if(!GemmaModel.installed(context))return@withContext "Learning roadmaps and timers are ready. Install the Gemma model for general AI questions."
        if(question.length>600)return@withContext "Please ask a shorter question, up to 600 characters."
        mutex.withLock {
            val engine=load(context.applicationContext)
            val first=clean(engine.generate(prompt(question,false),180,0.65f))
            if(!AnswerQuality.repetitive(first))return@withLock first
            val second=clean(engine.generate(prompt(question,true),100,0.8f))
            if(AnswerQuality.repetitive(second))AnswerQuality.fallback else second
        }
    }
    suspend fun release()=withContext(Dispatchers.IO){mutex.withLock{native?.close();native=null}}
}
