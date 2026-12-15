package com.example.localai

import java.util.Locale

/** Curated, deterministic offline plans; no network or model inference needed. */
object LearningRoadmaps {
    private data class Plan(val name:String,val weeks:List<String>,val project:String)
    private val plans=linkedMapOf(
        Regex("\\b(chemistry|chemical science)\\b") to Plan("Chemistry",listOf(
            "Atoms, elements and the periodic table. Draw atomic models and explain periodic trends.",
            "Bonding, formulas and the mole. Solve ten mole and molar-mass exercises; check units.",
            "Chemical equations, stoichiometry and solutions. Balance equations on paper and solve concentration problems.",
            "Acids, bases, energy and equilibrium. Use textbook simulations and teacher-approved lab activities.",
            "Organic chemistry foundations. Identify functional groups and practice naming simple molecules.",
            "Review weak areas using mixed problems and a timed practice test; explain every mistake."
        ),"Create a concept map connecting atoms, bonding, reactions and energy; solve and explain five unfamiliar textbook questions."),
        Regex("\\b(mathematics|maths?|algebra|calculus|geometry)\\b") to Plan("Mathematics",listOf(
            "Diagnose gaps in arithmetic, fractions, ratios and negative numbers. Practice until you can explain each operation.",
            "Master algebra: equations, inequalities and rearranging formulas. Solve problems without looking at worked solutions first.",
            "Study functions, graphs and coordinate geometry. Sketch and compare examples.",
            "Practice geometry and trigonometry, using diagrams and proofs rather than memorizing rules alone.",
            "Introduce sequences, probability and statistics; move into calculus when algebra and functions are secure.",
            "Complete mixed, timed practice; maintain an error log and revisit earlier topics."
        ),"Solve ten unfamiliar problems and explain why each method works."),
        Regex("\\b(programming|coding|python|software|computer science|java|javascript)\\b") to Plan("Programming",listOf(
            "Choose one language, such as Python. Learn variables, types, input and output; write small programs.",
            "Learn conditions, loops and functions. Implement a quiz and a calculator.",
            "Work with lists, dictionaries, files and errors. Build a small task tracker.",
            "Learn debugging, tests and basic Git. Reproduce bugs and fix them using test cases.",
            "Study algorithms, data structures and program design. Compare simple solutions.",
            "Build and document an independent project, then ask someone to review your code."
        ),"Create a working study planner with tests and a README; explain your design choices."),
        Regex("\\b(physics|mechanics|astronomy)\\b") to Plan("Physics",listOf(
            "Review algebra, units, dimensions and vectors. Check units in every answer.",
            "Learn motion and Newton's laws. Draw free-body diagrams and solve mechanics problems.",
            "Study work, energy and momentum. Compare conservation-based solutions.",
            "Explore waves, oscillations and basic optics using simulations and textbook exercises.",
            "Learn introductory electricity, magnetism and circuits through low-voltage classroom examples.",
            "Solve mixed problems and explain predictions before checking results."
        ),"Use a safe pendulum simulation or classroom experiment to compare measurements with predictions."),
        Regex("\\b(biology|biological science)\\b") to Plan("Biology",listOf(
            "Learn cell structures and their functions. Draw and label cells from memory.",
            "Study biomolecules, enzymes and metabolism. Explain how structure affects function.",
            "Learn genetics, DNA and inheritance. Solve simple inheritance exercises.",
            "Study evolution and ecology; explain examples using evidence rather than memorization.",
            "Explore human organ systems using diagrams and textbook case studies.",
            "Review with retrieval quizzes and practice explaining biological processes aloud."
        ),"Produce a diagram-based explanation of how cells, organs and ecosystems connect."),
        Regex("\\b(english|language|writing|communication)\\b") to Plan("English and communication",listOf(
            "Assess reading, writing, vocabulary and speaking. Keep a short daily journal.",
            "Practice grammar in context; revise sentences for clarity and accuracy.",
            "Read short articles and summarize their arguments without copying.",
            "Write structured paragraphs with a claim, evidence and explanation.",
            "Practice speaking aloud, recording yourself and reviewing clarity.",
            "Write a longer essay and revise it using feedback and an editing checklist."
        ),"Give a three-minute presentation and write a polished one-page explanation."),
        Regex("\\b(genius|study|studying|learning|student|grades?|exam|intelligen\\w*|memory|critical thinking|focus)\\b") to Plan("Learning and independent thinking",listOf(
            "Set a measurable skill goal. Take a baseline quiz and identify three gaps. Schedule two focused study sessions each day.",
            "Use active recall: close the book, write what you remember, then correct omissions. Review after one, three and seven days.",
            "Use deliberate practice: solve problems slightly above your level and keep an error log. Explain each correction.",
            "Build mental models: draw relationships, explain ideas in plain language and compare examples with counterexamples.",
            "Transfer knowledge: combine topics in an unfamiliar problem or project. Seek feedback and revise your approach.",
            "Take a fresh practice assessment, compare with your baseline and plan the next six weeks."
        ),"Choose one subject, teach a difficult concept without notes, and solve a new problem to demonstrate understanding.")
    )
    private val intent=Regex("\\b(road\\s*map|learning plan|study plan|curriculum|syllabus|learning path|step.by.step|how (?:do|can|should) i (?:learn|master|become|study|get better)|how to (?:learn|master|become|study|get better)|want to (?:learn|master|become|study)|teach me|learn .{1,50} from scratch|become (?:a|an)\\b|[0-9]+[ -](?:day|week|month) (?:plan|roadmap))\\b",RegexOption.IGNORE_CASE)
    private val followup=Regex("^(?:give me (?:a |the )?|make (?:me )?(?:a |the )?|show (?:me )?(?:a |the )?)?(?:road\\s*map|(?:study|learning) plan|steps)(?: please)?[.!?]?$",RegexOption.IGNORE_CASE)
    fun isRequest(raw:String)=intent.containsMatchIn(raw)||followup.matches(raw.trim())
    fun answer(raw:String,previousUser:String?=null):String?{
        if(!isRequest(raw))return null
        val subject=if(followup.matches(raw.trim())) previousUser.orEmpty() else raw
        val plan=plans.entries.firstOrNull{it.key.containsMatchIn(subject.lowercase(Locale.ROOT))}?.value
        if(plan==null){
            // Do not pretend a generic plan contains domain-specific facts.
            return "GENERAL LEARNING ROADMAP (adapt to your subject)\n\n"+
                "Week 1 - Assess your starting level. Choose a clear skill and one reputable beginner resource.\n"+
                "Week 2 - Study core concepts, make retrieval questions and test yourself without notes.\n"+
                "Week 3 - Practice beginner exercises; keep a log of errors and fix them.\n"+
                "Week 4 - Complete a small project or exam-style problem independently.\n"+
                "Week 5 - Ask for feedback, study weak topics and practice mixed questions.\n"+
                "Week 6 - Repeat your baseline assessment and plan the next level.\n\n"+
                "Daily: 10 min recall, 25 min learning, 25 min practice, 5 min reflection.\n"+
                "Tell me the specific subject and current level to use a more focused plan."
        }
        return buildString {
            append(plan.name.uppercase(Locale.ROOT)).append(" - 6-WEEK STARTER ROADMAP\n\n")
            plan.weeks.forEachIndexed { index,step -> append("Week ").append(index+1).append(" - ").append(step).append("\n\n") }
            append("Daily routine (65 minutes): 10 min active recall, 20 min learning, 30 min practice, 5 min reflection.\n\n")
            append("Milestone: ").append(plan.project)
            append("\n\nAdvance when you can explain the concept without notes and complete new exercises independently.")
        }
    }
}
