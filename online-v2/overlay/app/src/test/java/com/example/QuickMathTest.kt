package com.example

import com.example.localai.QuickMath
import org.junit.Assert.*
import org.junit.Test

class QuickMathTest {
    @Test fun percentageUsesExactArithmetic() {
        assertTrue(QuickMath.answer("What is 15% of 80? Show the calculation.")!!.endsWith("= 12."))
    }
    @Test fun absentStudentsAreSubtracted() {
        assertEquals("6 of the 24 students are absent, so 18 are present.",
                     QuickMath.answer("A class has 24 students and one quarter are absent. How many are present?"))
    }
    @Test fun unrelatedQuestionsUseModel() {
        assertNull(QuickMath.answer("Explain photosynthesis."))
    }
}
