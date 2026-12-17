package com.example.localai

import java.util.Locale

object AnswerQuality {
    private val word=Regex("[a-z]+")
    private val common=setOf("the","a","an","to","and","of","in","is","it","for","you","your","can","with","that","on","are","be","as","or","by","this")
    fun repetitive(text:String):Boolean {
        val w=word.findAll(text.lowercase(Locale.ROOT)).map{it.value}.toList()
        if(w.isEmpty())return !text.any { it.isDigit() }
        if(w.count{it=="useful"}>=3)return true
        if(w.zipWithNext().any{(a,b)->a==b && a !in common})return true
        if(w.size>=10){
            val content=w.filter{it !in common}
            if(content.size>=6 && content.groupingBy{it}.eachCount().values.any{it>=4&&it*3>=content.size})return true
            val trigrams=w.windowed(3).groupingBy{it}.eachCount()
            if(trigrams.values.any{it>=3})return true
            if(w.size>=18&&w.distinct().size*3<w.size)return true
        }
        return false
    }
    const val fallback="I couldn't produce a clear answer. Try a shorter question, or ask for a roadmap for a specific subject."
}
