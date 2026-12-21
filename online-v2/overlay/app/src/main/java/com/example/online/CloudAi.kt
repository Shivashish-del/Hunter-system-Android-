package com.example.online
import android.content.Context
import com.example.R
import com.google.android.gms.tasks.Task
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

object CloudAi {
    private val http = OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(55, TimeUnit.SECONDS).callTimeout(65, TimeUnit.SECONDS).build()
    private suspend fun <T> Task<T>.awaitResult(): T = suspendCancellableCoroutine { c ->
        addOnCompleteListener { task ->
            if (!c.isActive) return@addOnCompleteListener
            if (task.isSuccessful) c.resume(task.result)
            else c.resumeWithException(task.exception ?: IllegalStateException("Authentication failed"))
        }
    }
    fun isConfigured(context: Context): Boolean = runCatching {
        val endpoint = context.getString(R.string.hunter_ai_endpoint).trim().trimEnd('/')
        endpoint.startsWith("https://") && !endpoint.endsWith(".invalid")
    }.getOrDefault(false)

    suspend fun health(context: Context): Boolean = withContext(Dispatchers.IO) {
        if (!isConfigured(context)) return@withContext false
        val endpoint = context.getString(R.string.hunter_ai_endpoint).trim().trimEnd('/')
        val probe = OkHttpClient.Builder().connectTimeout(4, TimeUnit.SECONDS)
            .readTimeout(4, TimeUnit.SECONDS).callTimeout(5, TimeUnit.SECONDS).build()
        val request = Request.Builder().url(endpoint + "/health").get().build()
        try {
            probe.newCall(request).execute().use { response ->
                response.isSuccessful && JSONObject(response.body?.string() ?: "{}").optBoolean("ok")
            }
        } catch (_: Exception) { false }
        finally { probe.dispatcher.executorService.shutdown() }
    }

    suspend fun chat(context: Context, messages: List<Pair<String,String>>): String = withContext(Dispatchers.IO) {
        val endpoint = context.getString(R.string.hunter_ai_endpoint).trim().trimEnd('/')
        check(endpoint.startsWith("https://") && endpoint.length > 8) { "Online AI has not been connected to a server yet." }
        val auth = try { FirebaseAuth.getInstance() } catch (_: Exception) { error("AI authentication is not configured yet.") }
        val user = auth.currentUser ?: auth.signInAnonymously().awaitResult().user ?: error("Could not sign in.")
        val token = user.getIdToken(false).awaitResult().token ?: error("Could not authenticate.")
        val history = JSONArray()
        messages.takeLast(6).forEach { (role,text) ->
            history.put(JSONObject().put("role",if(role=="YOU")"user" else "assistant").put("content",text.take(3000)))
        }
        val body=JSONObject().put("messages",history).toString()
        val req=Request.Builder().url(endpoint+"/v1/chat").header("Authorization","Bearer "+token)
            .post(body.toRequestBody("application/json".toMediaType())).build()
        http.newCall(req).execute().use { response ->
            if(!response.isSuccessful) error(when(response.code){401,403->"AI authentication failed.";429->"AI usage limit reached.";else->"Online AI is temporarily unavailable."})
            val answer=JSONObject(response.body?.string()?:"{}").optString("answer")
            check(answer.isNotBlank()){"AI returned an empty answer."}; answer
        }
    }
}
