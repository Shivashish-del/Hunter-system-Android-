package com.example.localai

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

object CompactAi {
    private fun connected(context:Context,wifiOnly:Boolean):Boolean {
        val manager=context.getSystemService(Context.CONNECTIVITY_SERVICE) as? ConnectivityManager?:return false
        val network=manager.activeNetwork?:return false
        val capabilities=manager.getNetworkCapabilities(network)?:return false
        return capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
            (!wifiOnly || capabilities.hasTransport(NetworkCapabilities.TRANSPORT_WIFI))
    }
    private val mutex=Mutex()
    private var native:NativeLlama?=null
    private suspend fun load(context:Context):NativeLlama{
        native?.let{return it}
        val model=GemmaModel.checkedFile(context)
        val engine=NativeLlama()
        try {
            // Realme 8 class devices have two performance cores; avoid a third
            // generation thread competing on a slower core.
            engine.load(model.absolutePath,1024,2)
            native=engine
            return engine
        } catch(e:Throwable){engine.close();throw e}
    }
    suspend fun warm(context:Context)=withContext(Dispatchers.IO){mutex.withLock{load(context.applicationContext);Unit}}
    // Fixed public knowledge endpoint; no arbitrary URLs or conversation history.
    private val retrievalMutex=Mutex()
    private var lastLookup=0L
    private val researchCache=mutableMapOf<String,Pair<Long,Pair<String,String>>>()
    private suspend fun lookup(question:String):Pair<String,String>?=withContext(Dispatchers.IO){
        retrievalMutex.withLock {
            val now=android.os.SystemClock.elapsedRealtime()
            researchCache[question]?.let { (saved, result) ->
                if(now-saved<24*60*60*1000L)return@withLock result
            }
            if(lastLookup!=0L && now-lastLookup<3000L)return@withLock null
            lastLookup=now
            if(question.contains('@') || Regex("[0-9]{7,}").containsMatchIn(question))return@withLock null
            val query=java.net.URLEncoder.encode(question.take(160),"UTF-8")
            // Direct public scholarly API, no owner-operated server or API key.
            if(Regex("(?i)\\b(paper|papers|doi|scholarly|journal|publication|research study)\\b").containsMatchIn(question)){
                scholarlySearch(query)?.let{researchCache[question]=now to it;return@withLock it}
            }
            val url=java.net.URL("https://en.wikipedia.org/w/api.php?action=query&generator=search&gsrsearch="+query+"&gsrlimit=1&prop=extracts&exintro=1&explaintext=1&exchars=500&format=json&formatversion=2")
            val connection=url.openConnection() as javax.net.ssl.HttpsURLConnection
            try {
                connection.instanceFollowRedirects=false
                connection.connectTimeout=5000
                connection.readTimeout=5000
                connection.setRequestProperty("User-Agent","HunterAndroid/1.0 (https://github.com/Shivashish-del/Hunter-system-Android-)")
                if(connection.responseCode!=200)return@withLock null
                val bytes=java.io.ByteArrayOutputStream()
                connection.inputStream.use { input ->
                    val buffer=ByteArray(4096)
                    while(true){
                        val n=input.read(buffer)
                        if(n<0)break
                        if(bytes.size()+n>32768)return@withLock null
                        bytes.write(buffer,0,n)
                    }
                }
                val page=org.json.JSONObject(bytes.toString("UTF-8")).optJSONObject("query")?.optJSONArray("pages")?.optJSONObject(0)?:return@withLock null
                val id=page.optLong("pageid",0)
                val extract=page.optString("extract").replace('<',' ').replace('>',' ').take(500)
                if(id<=0 || extract.isBlank())null else Pair(extract,"https://en.wikipedia.org/?curid="+id).also{researchCache[question]=now to it}
            } catch(e:CancellationException){throw e} catch(e:Exception){null} finally {connection.disconnect()}
        }
    }
    private fun scholarlySearch(query:String):Pair<String,String>? {
        val connection=try {
            java.net.URL("https://api.crossref.org/works?query="+query+"&rows=2&select=DOI,title,publisher,published").openConnection() as javax.net.ssl.HttpsURLConnection
        } catch(e:Exception){return null}
        try {
            connection.instanceFollowRedirects=false
            connection.connectTimeout=5000
            connection.readTimeout=5000
            connection.setRequestProperty("User-Agent","HunterAndroid/1.0 (https://github.com/Shivashish-del/Hunter-system-Android-)")
            if(connection.responseCode!=200)return null
            val bytes=java.io.ByteArrayOutputStream()
            connection.inputStream.use { input ->
                val buffer=ByteArray(4096)
                while(true){
                    val n=input.read(buffer)
                    if(n<0)break
                    if(bytes.size()+n>32768)return null
                    bytes.write(buffer,0,n)
                }
            }
            val items=org.json.JSONObject(bytes.toString("UTF-8")).optJSONObject("message")?.optJSONArray("items")?:return null
            val excerpts=mutableListOf<String>()
            val links=mutableListOf<String>()
            for(i in 0 until minOf(items.length(),2)){
                val item=items.optJSONObject(i)?:continue
                val doi=item.optString("DOI")
                if(!Regex("10\\.[0-9]{4,9}/[^\\s<>?#]+").matches(doi) || doi.length>200)continue
                val title=item.optJSONArray("title")?.optString(0).orEmpty().replace('<',' ').replace('>',' ').take(180)
                if(title.isBlank())continue
                excerpts.add("Publication title (metadata only, not findings): "+title)
                links.add("https://doi.org/"+doi)
            }
            return if(links.isEmpty())null else Pair(excerpts.joinToString("\n"),links.joinToString("\n"))
        } catch(e:Exception){return null} finally {connection.disconnect()}
    }
    private fun clean(raw:String)=LocalSafety.safeOutput(raw.substringBefore("<end_of_turn>").substringBefore("<start_of_turn>").substringBefore("<|im_end|>").substringBefore("<|im_start|>"))
    suspend fun chat(context:Context,messages:List<Pair<String,String>>,useInternet:Boolean=false,wifiOnly:Boolean=false,fast:Boolean=true,
                     onPartial:((String)->Unit)?=null):String=withContext(Dispatchers.Default){
        val question=messages.lastOrNull{it.first=="YOU"}?.second.orEmpty().trim()
        LocalSafety.gate(question)?.let{return@withContext it}
        if(question.isBlank())return@withContext "Please enter a question."
        val previous=messages.filter{it.first=="YOU"}.dropLast(1).lastOrNull()?.second
        if(question.trim().matches(Regex("(?i)^(?:give me (?:a |the )?)?(?:road\\s*map|steps|study plan)[.!?]?$"))&&previous!=null){
            LocalSafety.gate(previous)?.let{return@withContext it}
        }
        AutomaticRoadmaps.answer(question,previous)?.let{return@withContext it}
        QuickMath.answer(question)?.let{return@withContext it}
        OfflineFacts.answer(question,previous)?.let{return@withContext it}
        if(question.length>600)return@withContext "Please ask a shorter question, up to 600 characters."
        // Explicit research prefix avoids silently sending private chat to a third party.
        val research=question.startsWith("research:",ignoreCase=true)
        val topic=if(research)question.substringAfter(":").trim() else question
        LocalSafety.gate(topic)?.let{return@withContext it}
        val privateLooking=Regex("(?i)\\b(i|my|me|mine|our|we)\\b").containsMatchIn(topic)
        val evidence=if((research||useInternet&&!privateLooking)&&connected(context,wifiOnly))lookup(topic) else null
        if(research && evidence==null)return@withContext "Online research unavailable. Try again with a short, non-private topic."
        if(evidence!=null)return@withContext "Public source excerpt (check the source for context):\n"+evidence.first+"\n\nSource: "+evidence.second
        if(!GemmaModel.installed(context))return@withContext "Learning roadmaps and timers are ready. Install the local model for general AI questions."
        mutex.withLock {
            val engine=load(context.applicationContext)
            val outputLimit=if(fast)64 else 112
            val answer=clean(engine.generate(ChatPrompt.build(topic,messages,false,GemmaModel.template(context),fast),outputLimit,0.05f){ partial ->
                if(onPartial!=null && partial.isNotBlank())onPartial(clean(partial))
            })
            if(AnswerQuality.repetitive(answer))AnswerQuality.fallback else answer
        }
    }
    /** Offline-only System path: no retrieval, cloud client or model-authored actions. */
    suspend fun systemGenerate(context:Context,instruction:String):String=withContext(Dispatchers.IO){
        require(instruction.length<=1400)
        mutex.withLock {
            val engine=load(context.applicationContext)
            val formatted=ChatPrompt.systemInstruction(instruction,GemmaModel.template(context))
            clean(engine.generate(formatted,96,0.1f))
        }
    }
    suspend fun release()=withContext(Dispatchers.IO){mutex.withLock{native?.close();native=null}}
}

