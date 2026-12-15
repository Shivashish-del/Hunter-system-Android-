package com.example
import com.example.localai.AnswerQuality
import com.example.localai.LearningRoadmaps
import org.junit.Assert.*
import org.junit.Test
class LearningRoadmapsTest {
    @Test fun chemistryRoadmap(){val p=LearningRoadmaps.answer("Give me a roadmap to learn chemistry")!!;assertTrue(p.contains("Week 6"));assertTrue(p.contains("stoichiometry"));assertTrue(p.contains("Milestone"))}
    @Test fun programmingRoadmap(){assertTrue(LearningRoadmaps.answer("How to become a programmer and learn Python")!!.contains("debugging"))}
    @Test fun studyRoadmap(){assertTrue(LearningRoadmaps.answer("How to become a genius")!!.contains("active recall"))}
    @Test fun ordinaryQuestionDoesNotTrigger(){assertNull(LearningRoadmaps.answer("What is gravity?"))}
    @Test fun followupUsesSubject(){assertTrue(LearningRoadmaps.answer("roadmap","I want to study physics")!!.contains("Newton"))}
    @Test fun unknownSubjectClearlyGeneric(){assertTrue(LearningRoadmaps.answer("roadmap for architecture")!!.contains("GENERAL LEARNING ROADMAP"))}
    @Test fun usefulLoop(){assertTrue(AnswerQuality.repetitive("It is useful to be useful and useful and useful."))}
    @Test fun repeatedPhrase(){assertTrue(AnswerQuality.repetitive("Practice every day and practice every day and practice every day."))}
    @Test fun normalAnswer(){assertFalse(AnswerQuality.repetitive("Practice recall daily. Solve new problems and review mistakes."))}
}
