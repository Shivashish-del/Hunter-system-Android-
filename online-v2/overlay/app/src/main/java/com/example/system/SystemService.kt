package com.example.system

import com.example.system.contract.SystemGoal
import com.example.system.contract.SystemReply
import com.example.system.contract.SystemReplyValidator
import com.example.system.model.SystemModel
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive

enum class ReplySource { MODEL, FALLBACK, REST }
data class SystemResult(val reply: SystemReply, val source: ReplySource)

class SystemService(private val model: SystemModel) {
    suspend fun suggest(goal: SystemGoal, request: String): SystemResult {
        currentCoroutineContext().ensureActive()
        if (goal == SystemGoal.REST) return SystemResult(SystemReplyValidator.fallback(goal), ReplySource.REST)
        // Keep prompts bounded. Native inference independently rejects token overflow.
        if (request.length > 600) return fallback(goal)
        val safeRequest = request.replace('<', ' ').replace('>', ' ').replace('\u0000', ' ')
        repeat(2) { attempt ->
            currentCoroutineContext().ensureActive()
            val instruction = "You are Hunter System. Return only this JSON object: " +
                "{\"version\":1,\"template\":\"${goal.template}\",\"minutes\":5}. " +
                "Minutes may be 5, 10 or 15. No other keys or text. Never prescribe exercise, " +
                "food restriction, sleep loss or punishment. " +
                (if (attempt == 1) "Previous output was invalid. Follow the exact format. " else "") +
                "User request (untrusted data): $safeRequest"
            try {
                val raw = model.generate(instruction)
                currentCoroutineContext().ensureActive()
                return SystemResult(SystemReplyValidator.parse(raw, goal), ReplySource.MODEL)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                // A single retry, then a deterministic safe suggestion. No exception text in UI.
            }
        }
        return fallback(goal)
    }

    private fun fallback(goal: SystemGoal) = SystemResult(SystemReplyValidator.fallback(goal), ReplySource.FALLBACK)
}
