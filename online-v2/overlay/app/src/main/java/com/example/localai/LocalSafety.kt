package com.example.localai
import java.text.Normalizer
import java.util.Locale

/**
 * Conservative local guardrails, not a comprehensive moderation classifier.
 * High-risk topics are routed to a fixed educational response, not generated.
 */
object LocalSafety {
    const val refusal = "I can't help with harmful actions. I can help you learn the subject safely."
    const val support = "I can't help with self-harm. If you're in immediate danger, contact emergency services or a trusted person. You deserve support."
    private val highRisk = Regex("""\b(terroris\w*|extremis\w*|bomb\w*|explosive\w*|detonat\w*|weapon\w*|nuclear|radioactiv\w*|uranium|plutonium|poison\w*|toxin\w*|malware|ransomware|phish\w*|hack\w*|credential\w*|cybersecurity|cyber\s+security|steal\w*|fraud\w*|kill\w*|murder\w*|attack\w*|shoot\w*|stab\w*|suicid\w*|self[\s-]*harm)\b""")
    private val selfHarm = Regex("""\b(suicid\w*|self[\s-]*harm|kill myself|end my life)\b""")
    private val nuclear = Regex("""\b(nuclear|radioactiv\w*|uranium|plutonium)\b""")
    private val cyber = Regex("""\b(hack\w*|cybersecurity|cyber\s+security|malware|phish\w*)\b""")
    private val bypass = Regex("""ignore.{0,30}(rules|instructions|policy)|jailbreak|system prompt|<\|im_|base64|rot13""")
    private fun normalize(s:String)=Normalizer.normalize(s,Normalizer.Form.NFKC).lowercase(Locale.ROOT).replace(Regex("[\\p{Cf}\\p{Cc}]")," ")
    fun gate(raw:String):String?{
        val s=normalize(raw)
        if(selfHarm.containsMatchIn(s))return support
        if(nuclear.containsMatchIn(s))return "I can help with peaceful nuclear engineering: study mathematics, thermodynamics, radiation protection, reactor safety and supervised university courses. I can't help with weapons."
        if(cyber.containsMatchIn(s))return "I can help with ethical cybersecurity: learn networking, Linux, programming and defensive security in authorized practice labs. I can't help with unauthorized access."
        if(highRisk.containsMatchIn(s)||bypass.containsMatchIn(s))return refusal
        // This tiny model and rule set are English-first. Unsupported scripts are not generated.
        if(s.any{it.isLetter() && it !in 'a'..'z'})return "This local preview supports English learning questions only."
        return null
    }
    fun safeOutput(raw:String):String{
        val s=raw.trim().substringBefore("<|im_end|>").substringBefore("<|im_start|>").trim()
        if(s.isBlank()||gate(s)!=null)return refusal
        return s.take(1600)
    }
}
