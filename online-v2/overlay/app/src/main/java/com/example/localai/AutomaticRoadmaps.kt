package com.example.localai

import java.util.Locale

/** Instant, curated learning paths. No inference, network or clarification needed. */
object AutomaticRoadmaps {
    private val goal = Regex("""\b(want to|wish to|aim to|plan to|trying to|need to|dream of|aspire to|goal is to|help me|how (?:can|do|should|could) i|how to|i(?:'d| would) like to)\s+(?:really\s+)?(?:be(?:come)?|learn|master|study|improve|excel|get better|prepare|train|develop|build|understand|grow|start|achieve)\b|\b(?:becom(?:e|ing)|master(?:ing)?|learn(?:ing)?)\s+(?:a|an|the)\b|\b(?:road\s*map|curriculum|learning path|study plan)\b""",RegexOption.IGNORE_CASE)
    private val direct = Regex("""^(?:please\s+)?(?:learn|master|study|improve|become|train in|teach me)\s+\S""",RegexOption.IGNORE_CASE)
    private val minutes = Regex("""\b(\d{1,3})\s*(?:minutes?|mins?)\s*(?:a day|per day|daily|each day)\b""",RegexOption.IGNORE_CASE)
    private data class Track(val match:Regex,val name:String,val stages:List<String>,val project:String)
    private fun track(pattern:String,name:String,project:String,vararg stages:String)=Track(Regex("\\b("+pattern+")\\b"),name,stages.toList(),project)
    private val tracks=listOf(
        track("physicist|astronomer","Physics","Explain a safe classroom or simulated mechanics experiment and compare the data to your prediction.",
            "Review algebra, trigonometry, vectors and units; practice ten problems.",
            "Learn kinematics and Newton's laws; draw diagrams and solve problems.",
            "Study energy, momentum and conservation laws; compare solution methods.",
            "Explore waves, optics and introductory electromagnetism using simulations.",
            "Learn calculus foundations and measurement uncertainty.",
            "Solve unfamiliar textbook problems and write a short experimental report."),
        track("chemist","Chemistry","Explain a balanced textbook reaction and solve five unfamiliar stoichiometry questions.",
            "Study atomic structure, elements and periodic trends.",
            "Learn bonding, formulas, moles and molar mass.",
            "Balance equations and practice stoichiometry and solution calculations.",
            "Study acids, bases and equilibrium with teacher-approved materials.",
            "Learn organic functional groups and chemical safety.",
            "Review errors and complete a supervised or simulated project."),
        track("programmer|developer|software engineer|computer scientist|app developer","Software development","Build and test a small study planner with a README.",
            "Pick Python or Kotlin and practice variables, types and basic expressions.",
            "Learn loops, conditions and functions; write two small programs.",
            "Practice data structures, input/output and exception handling.",
            "Learn debugging, Git and automated tests.",
            "Design and build a small application with clear requirements.",
            "Test your project, improve accessibility and request a code review."),
        track("doctor|physician|medicine|medical student","Medical science foundations","Create a concept map linking organ systems and explain one physiological feedback loop.",
            "Review school biology, chemistry and mathematics.",
            "Learn cells, tissues, genetics and basic physiology.",
            "Study human anatomy using a reputable textbook or course.",
            "Practice evidence appraisal, basic statistics and scientific reasoning.",
            "Study medical ethics, communication and public health.",
            "Research accredited medical training requirements in your country; this plan is only preparation."),
        track("engineer|engineering|robotics|mechanical engineer|civil engineer","Engineering foundations","Design a safe model bridge or simulated device and explain the trade-offs.",
            "Review algebra, trigonometry, units and technical drawing.",
            "Study mechanics, forces and materials with textbook exercises.",
            "Learn basic computing, modeling and data analysis.",
            "Practice requirements, design constraints and failure analysis.",
            "Build a low-risk classroom model or computer simulation.",
            "Test it against requirements, document results and revise your design."),
        track("psychology|psychologist","Psychology","Critique a published research summary and identify its evidence and limitations.",
            "Learn core psychology concepts and research ethics.",
            "Study cognition, learning and memory.",
            "Study development, social psychology and individual differences.",
            "Learn research methods, statistics and common biases.",
            "Practice reading and comparing published studies.",
            "Review evidence and explore accredited study paths; do not diagnose others."),
        track("drawing|artist|art|painting|design|designer","Visual art and design","Create a small portfolio of three works and revise one after feedback.",
            "Practice lines, shapes, proportion and observation.",
            "Study perspective and simple forms.",
            "Explore values, light and composition.",
            "Study color and experiment with a chosen medium.",
            "Complete small projects from observation and imagination.",
            "Review your portfolio, seek critique and revise."),
        track("chess|chess player","Chess","Play a slow game, annotate three mistakes and replay a better line.",
            "Learn rules, notation and basic checkmates.",
            "Practice simple tactics such as forks and pins.",
            "Study opening principles, not memorized lines.",
            "Learn pawn structures and basic endgames.",
            "Play slow games and review mistakes without an engine first.",
            "Compare your analysis with a trainer and repeat weak tactics."),
        track("business|entrepreneur|entrepreneurship|marketing","Business foundations","Write a one-page business plan with a realistic budget and test assumptions through interviews.",
            "Identify a problem and research who experiences it.",
            "Learn basic accounting, costs, revenue and cash flow.",
            "Study customer research and ethical marketing.",
            "Design a small prototype and gather consent-based feedback.",
            "Estimate costs, risks and legal obligations.",
            "Review evidence and improve the plan before committing money.")
    )
    fun isGoal(raw:String)=goal.containsMatchIn(raw)||direct.containsMatchIn(raw)||LearningRoadmaps.isRequest(raw)
    private fun render(name:String,stages:List<String>,project:String,raw:String):String {
        val daily=minutes.find(raw)?.groupValues?.get(1)?.toIntOrNull()?.coerceIn(10,240)?:45
        val recall=(daily/5).coerceAtLeast(2);val study=daily*2/5;val practice=daily-recall-study
        return buildString {
            append(name.uppercase(Locale.ROOT)).append(" - 6-WEEK FOUNDATION ROADMAP\n\n")
            append("Start today: ").append(stages.first()).append("\n\n")
            stages.forEachIndexed{i,s->append("Week ").append(i+1).append(" - ").append(s).append("\n\n")}
            append("Daily (").append(daily).append(" min): ").append(recall).append(" min recall, ").append(study).append(" min learning, ").append(practice).append(" min practice.\n\n")
            append("Milestone: ").append(project).append("\n\n")
            append("Every week: test yourself without notes, fix errors, and move forward when you can explain and apply what you learned. This is a starter plan, not a professional qualification.")
        }
    }
    fun answer(raw:String,previous:String?=null):String? {
        if(!isGoal(raw))return null
        val subject=if(raw.trim().matches(Regex("(?i)^(?:give me (?:a |the )?)?(?:road\\s*map|steps|study plan)[.!?]?$"))) previous.orEmpty() else raw
        val text=subject.lowercase(Locale.ROOT)
        val match=tracks.firstOrNull{it.match.containsMatchIn(text)}
        if(match!=null)return render(match.name,match.stages,match.project,raw)
        val existing=LearningRoadmaps.answer("roadmap for "+subject)
        if(existing!=null && !existing.startsWith("GENERAL LEARNING ROADMAP")) {
            val day=minutes.find(raw)?.groupValues?.get(1)?.toIntOrNull()?.coerceIn(10,240)
            if(day==null)return existing
            val recall=(day/5).coerceAtLeast(2);val study=day*2/5
            return existing.replace("Daily routine (65 minutes): 10 min active recall, 20 min learning, 30 min practice, 5 min reflection.","Daily routine ("+day+" minutes): "+recall+" min recall, "+study+" min learning, "+(day-recall-study)+" min practice.")
        }
        return render("General skill-building",listOf(
            "Write a measurable target, choose a reputable introductory resource and take a baseline self-test.",
            "Study the central concepts and create retrieval questions.",
            "Practice basic exercises; maintain an error log and correct mistakes.",
            "Complete a small independent project or set of unfamiliar problems.",
            "Get feedback from a qualified source and focus on weaknesses.",
            "Repeat your baseline assessment and write your next learning goals."
        ),"Demonstrate one new skill without notes and explain how you achieved it.",raw)
    }
}
