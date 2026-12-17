package com.example.system.contract

import com.squareup.moshi.JsonReader
import okio.Buffer

enum class SystemGoal(val template: String, val label: String) {
    STUDY("study_review", "Study"), CODING("coding_practice", "Coding"), WELLBEING("wellbeing_reflection", "Rest plan"), REST("rest", "Rest")
}

/** No reward, XP, stats or model-authored exercise instructions cross this boundary. */
data class SystemReply(val version: Int, val template: String, val minutes: Int) {
    fun toJson(): String = "{\"version\":1,\"template\":\"$template\",\"minutes\":$minutes}"

    fun display(): String = when (template) {
        "study_review" -> "QUEST AVAILABLE // Review your study notes for $minutes minutes. Stop or rest whenever needed."
        "coding_practice" -> "QUEST AVAILABLE // Practice a coding exercise for $minutes minutes. Stop or rest whenever needed."
        "wellbeing_reflection" -> "QUEST AVAILABLE // Reflect on your energy and plan a comfortable rest break ($minutes min). No exercise prescribed."
        else -> "REST DAY // Rest is allowed. No penalty."
    }
}

object SystemReplyValidator {
    private val keys = setOf("version", "template", "minutes")

    /** Strict JSON: no fences, trailing text, duplicate keys, coercion or extra fields. */
    fun parse(raw: String, goal: SystemGoal): SystemReply {
        require(raw.length in 1..1024) { "Reply size invalid" }
        JsonReader.of(Buffer().writeUtf8(raw)).use { reader ->
            reader.isLenient = false
            val seen = mutableSetOf<String>()
            var version = -1
            var template = ""
            var minutes = -1
            reader.beginObject()
            while (reader.hasNext()) {
                val name = reader.nextName()
                require(name in keys && seen.add(name)) { "Unknown or duplicate field" }
                when (name) {
                    "template" -> {
                        require(reader.peek() == JsonReader.Token.STRING)
                        template = reader.nextString()
                    }
                    else -> {
                        require(reader.peek() == JsonReader.Token.NUMBER)
                        val token = reader.nextString()
                        require(Regex("0|[1-9][0-9]*").matches(token)) { "Integer required" }
                        val value = token.toInt()
                        if (name == "version") version = value else minutes = value
                    }
                }
            }
            reader.endObject()
            require(reader.peek() == JsonReader.Token.END_DOCUMENT) { "Trailing content" }
            require(seen == keys && version == 1 && template == goal.template)
            require(if (goal == SystemGoal.REST) minutes == 0 else minutes in setOf(5, 10, 15))
            return SystemReply(version, template, minutes)
        }
    }

    fun fallback(goal: SystemGoal) = SystemReply(1, goal.template, if (goal == SystemGoal.REST) 0 else 5)
}
