package com.example.localai

import java.math.BigDecimal

/** Exact local arithmetic for common short questions; never evaluates code. */
object QuickMath {
    private val percent = Regex("(?i)\\b(\\d+(?:\\.\\d+)?)\\s*%\\s+of\\s+(\\d+(?:\\.\\d+)?)\\b")
    private val students = Regex("(?i)\\b(\\d+)\\s+students\\b")

    fun answer(question: String): String? {
        percent.find(question)?.let { match ->
            val rate = BigDecimal(match.groupValues[1])
            val amount = BigDecimal(match.groupValues[2])
            val result = rate.multiply(amount).divide(BigDecimal(100))
            return "${match.groupValues[1]}% of ${match.groupValues[2]} = " +
                "(${match.groupValues[1]} ÷ 100) × ${match.groupValues[2]} = ${result.stripTrailingZeros().toPlainString()}."
        }
        if (question.contains("absent", ignoreCase = true)) {
            val total = students.find(question)?.groupValues?.get(1)?.toIntOrNull() ?: return null
            val denominator = when {
                Regex("(?i)\\b(one quarter|a quarter|1/4)\\b").containsMatchIn(question) -> 4
                Regex("(?i)\\b(one third|a third|1/3)\\b").containsMatchIn(question) -> 3
                Regex("(?i)\\b(half|1/2)\\b").containsMatchIn(question) -> 2
                else -> return null
            }
            if (total % denominator != 0) return null
            val absent = total / denominator
            return "$absent of the $total students are absent, so ${total - absent} are present."
        }
        return null
    }
}
