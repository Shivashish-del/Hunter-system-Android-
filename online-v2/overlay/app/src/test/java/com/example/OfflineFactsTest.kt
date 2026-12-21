package com.example

import com.example.localai.OfflineFacts
import org.junit.Assert.*
import org.junit.Test

class OfflineFactsTest {
    @Test fun explainsPhasesWithoutEarthOrbitError() {
        val answer = OfflineFacts.answer("Explain why the Moon has phases. Include an observation I can make tonight.")!!
        assertTrue(answer.contains("orbits Earth"))
        assertTrue(answer.contains("sunlit half"))
        assertTrue(answer.contains("Tonight"))
    }

    @Test fun correctsFullMoonEclipseMisconception() {
        val answer = OfflineFacts.answer("Does a lunar eclipse happen at every full Moon?")!!
        assertTrue(answer.startsWith("No."))
        assertTrue(answer.contains("tilted"))
    }

    @Test fun comparisonUsesBothConcepts() {
        val answer = OfflineFacts.answer("Summarize the difference between Moon phases and eclipses in two sentences.")!!
        assertTrue(answer.contains("Moon phases"))
        assertTrue(answer.contains("lunar eclipse"))
        assertEquals(2, answer.count { it == '.' })
    }

    @Test fun unrelatedQuestionsStillUseModel() {
        assertNull(OfflineFacts.answer("Why does a rainbow form?"))
        assertNull(OfflineFacts.answer("How can I study chemistry?"))
    }
    @Test fun explainsSeasonsAndConduction() {
        assertTrue(OfflineFacts.answer("Why do we have seasons? Is Earth closer to the Sun in summer?")!!.contains("tilted axis"))
        assertTrue(OfflineFacts.answer("Why does a metal spoon feel colder than a wooden spoon?")!!.contains("conducts heat"))
    }
}
