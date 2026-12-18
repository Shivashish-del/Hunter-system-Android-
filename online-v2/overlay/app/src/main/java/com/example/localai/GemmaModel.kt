package com.example.localai

import android.content.Context
import android.net.Uri
import com.example.R
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.Locale

object GemmaModel {
    private val mutex=Mutex()
    private fun expectedBytes(c:Context)=c.getString(R.string.hunter_gemma_bytes).toLong()
    private fun expectedHash(c:Context)=c.getString(R.string.hunter_gemma_sha256)
    private fun modelDir(c:Context)=File(c.filesDir,"hunter_intelligence").apply{check(isDirectory||mkdirs())}
    fun file(c:Context)=File(modelDir(c),expectedHash(c)+".gguf")
    fun installed(c:Context)=runCatching{file(c).let{it.isFile&&it.length()==expectedBytes(c)}}.getOrDefault(false)
    fun label(c:Context)=c.getString(R.string.hunter_gemma_label)
    fun template(c:Context)=c.getString(R.string.hunter_model_template)
    fun sizeLabel(c:Context)=String.format(Locale.US,"%.0f MB",expectedBytes(c)/1000000.0)
    private fun hash(f:File):String{
        val digest=MessageDigest.getInstance("SHA-256")
        f.inputStream().buffered().use{input->
            val b=ByteArray(1024*1024)
            while(true){val n=input.read(b);if(n<0)break;digest.update(b,0,n)}
        }
        return digest.digest().joinToString(""){String.format(Locale.US,"%02x",it.toInt() and 255)}
    }
    suspend fun checkedFile(c:Context):File=withContext(Dispatchers.IO){
        val f=file(c)
        check(installed(c)&&hash(f)==expectedHash(c)){"Install the verified Gemma model first."}
        f
    }
    fun bundled(c:Context)=runCatching{c.assets.list("")?.contains("Hunter-Intelligence-1.0.gguf")==true}.getOrDefault(false)
    suspend fun installBundled(c:Context,onProgress:(Int)->Unit)=withContext(Dispatchers.IO){
        mutex.withLock {
            val f=file(c);val size=expectedBytes(c);val sha=expectedHash(c)
            if(installed(c)&&hash(f)==sha){onProgress(100);return@withLock}
            check(modelDir(c).usableSpace>size+50000000L){"Not enough free storage for Hunter AI."}
            val part=File(f.parentFile,f.name+".partial")
            try {
                var count=0L
                var last=-1
                c.assets.open("Hunter-Intelligence-1.0.gguf").buffered().use{input->part.outputStream().buffered().use{out->
                    val buffer=ByteArray(256*1024)
                    while(true){
                        coroutineContext.ensureActive()
                        val n=input.read(buffer);if(n<0)break
                        count+=n;check(count<=size){"Bundled model size mismatch."}
                        out.write(buffer,0,n)
                        val progress=(count*100/size).toInt()
                        if(progress!=last){last=progress;onProgress(progress)}
                    }
                }}
                check(count==size&&hash(part)==sha){"Bundled model checksum mismatch."}
                if(f.exists())check(f.delete())
                check(part.renameTo(f)){"Could not initialize Hunter AI."}
                onProgress(100)
            } finally {part.delete()}
        }
    }
    fun importOnly(c:Context)=c.getString(R.string.hunter_gemma_url).isBlank()
    suspend fun importFile(c:Context,uri:Uri,onProgress:(Int)->Unit)=withContext(Dispatchers.IO){
        mutex.withLock {
            val f=file(c);val size=expectedBytes(c);val sha=expectedHash(c)
            if(installed(c)&&hash(f)==sha){onProgress(100);return@withLock}
            check(modelDir(c).usableSpace>size+50000000L){"Not enough free storage."}
            val part=File(f.parentFile,f.name+".partial")
            try {
                var count=0L
                var last=-1
                val stream=c.contentResolver.openInputStream(uri)?:error("Could not open selected GGUF.")
                stream.buffered().use{input->part.outputStream().buffered().use{out->
                    val buffer=ByteArray(256*1024)
                    while(true){
                        coroutineContext.ensureActive()
                        val n=input.read(buffer);if(n<0)break
                        count+=n;check(count<=size){"Wrong model file size."}
                        out.write(buffer,0,n)
                        val progress=(count*100/size).toInt()
                        if(progress!=last){last=progress;onProgress(progress)}
                    }
                }}
                check(count==size&&hash(part)==sha){"Wrong model file or checksum mismatch."}
                if(f.exists())check(f.delete())
                check(part.renameTo(f)){"Could not install model."}
                onProgress(100)
            } finally {part.delete()}
        }
    }
    suspend fun download(c:Context,onProgress:(Int)->Unit)=withContext(Dispatchers.IO){
        mutex.withLock {
            val f=file(c);val size=expectedBytes(c);val sha=expectedHash(c)
            if(installed(c)&&hash(f)==sha){onProgress(100);return@withLock}
            check(modelDir(c).usableSpace>size+50000000L){"Not enough free storage for the model."}
            val part=File(f.parentFile,f.name+".partial")
            var connection:HttpURLConnection?=null
            try {
                val url=URL(c.getString(R.string.hunter_gemma_url))
                check(url.protocol=="https")
                connection=(url.openConnection() as HttpURLConnection).apply{
                    connectTimeout=20000;readTimeout=30000;instanceFollowRedirects=true
                    setRequestProperty("Accept-Encoding","identity")
                }
                check(connection.responseCode==200&&connection.url.protocol=="https"){"Model server unavailable."}
                val advertised=connection.contentLengthLong
                check(advertised<0||advertised==size){"Unexpected download size."}
                var count=0L
                var last=-1
                val digest=MessageDigest.getInstance("SHA-256")
                connection.inputStream.buffered().use{input->part.outputStream().buffered().use{out->
                    val buffer=ByteArray(256*1024)
                    while(true){
                        coroutineContext.ensureActive()
                        val n=input.read(buffer);if(n<0)break
                        count+=n;check(count<=size){"Download exceeded expected size."}
                        out.write(buffer,0,n);digest.update(buffer,0,n)
                        val progress=(count*100/size).toInt()
                        if(progress!=last){last=progress;onProgress(progress)}
                    }
                }}
                check(count==size){"Incomplete model download."}
                val got=digest.digest().joinToString(""){String.format(Locale.US,"%02x",it.toInt() and 255)}
                check(got==sha){"Model checksum mismatch."}
                if(f.exists())check(f.delete()){"Could not replace corrupt model."}
                check(part.renameTo(f)){"Could not install model."}
                onProgress(100)
            } finally {connection?.disconnect();part.delete()}
        }
    }
}
