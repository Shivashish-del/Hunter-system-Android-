package com.example
import com.example.localai.AnswerQuality
import com.example.localai.AutomaticRoadmaps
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
    @Test fun careerAutomaticallyGetsPlan(){val p=AutomaticRoadmaps.answer("I want to become a physicist")!!;assertTrue(p.contains("Newton"));assertTrue(p.contains("Week 6"))}
    @Test fun scientistGoal(){assertTrue(AutomaticRoadmaps.answer("I want to be a chemist")!!.contains("stoichiometry"))}
    @Test fun timeBudget(){assertTrue(AutomaticRoadmaps.answer("I want to learn chemistry 30 minutes daily")!!.contains("30 minutes"))}
    @Test fun unknownGoalNoFollowup(){val p=AutomaticRoadmaps.answer("I want to become an architect")!!;assertTrue(p.contains("Week 6"));assertFalse(p.contains("Tell me"))}
    @Test fun regularQuestionNotPlan(){assertNull(AutomaticRoadmaps.answer("What is gravity?"))}
    @Test fun directGoal(){assertTrue(AutomaticRoadmaps.answer("Learn Python")!!.contains("debugging"))}
}
