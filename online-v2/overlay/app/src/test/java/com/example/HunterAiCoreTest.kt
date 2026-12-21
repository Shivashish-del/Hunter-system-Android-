package com.example

import com.example.localai.AutomaticRoadmaps
import com.example.localai.ResearchCache
import com.example.localai.ResearchSourcePolicy
import org.junit.Assert.*
import org.junit.Test

class HunterAiCoreTest {
    @Test fun goalRequestsAreRecognizedForMandatoryResearch() {
        assertTrue(AutomaticRoadmaps.isGoal("I want to learn Android development"))
        assertTrue(AutomaticRoadmaps.isGoal("Give me a roadmap"))
        assertTrue(AutomaticRoadmaps.isGoal("Help me become a programmer"))
        assertFalse(AutomaticRoadmaps.isGoal("What is 2 + 2?"))
    }

    @Test fun researchCacheExpiresEntries() {
        val cache = ResearchCache(ttlMillis = 100L, maxEntries = 2)
        cache.put("topic", "evidence" to "https://example.org/source", 10L)
        assertEquals("evidence" to "https://example.org/source", cache.get("topic", 109L))
        assertNull(cache.get("topic", 110L))
    }

    @Test fun researchCacheEvictsLeastRecentlyUsedEntry() {
        val cache = ResearchCache(ttlMillis = 1000L, maxEntries = 2)
        cache.put("one", "a" to "https://example.org/a", 1L)
        cache.put("two", "b" to "https://example.org/b", 2L)
        assertNotNull(cache.get("one", 3L))
        cache.put("three", "c" to "https://example.org/c", 4L)
        assertNull(cache.get("two", 5L))
        assertNotNull(cache.get("one", 5L))
        assertNotNull(cache.get("three", 5L))
    }

    @Test fun researchCacheClearsExplicitly() {
        val cache = ResearchCache()
        cache.put("topic", "evidence" to "https://example.org/source", 1L)
        cache.clear()
        assertNull(cache.get("topic", 2L))
    }

    @Test fun researchSourcesAllowOnlyTrustedHttpsProviders() {
        val sources = ResearchSourcePolicy.verifiedUrls(
            "https://en.wikipedia.org/?curid=123\n" +
            "https://www.wikidata.org/wiki/Q42\n" +
            "https://openalex.org/W123456789\n" +
            "http://en.wikipedia.org/wiki/Unsafe\n" +
            "https://evil.example/forged\n" +
            "https://user@doi.org/10.1234/test\n" +
            "https://doi.org/10.1234/test"
        )
        assertEquals(
            listOf("https://en.wikipedia.org/?curid=123", "https://www.wikidata.org/wiki/Q42",
                "https://openalex.org/W123456789", "https://doi.org/10.1234/test"),
            sources
        )
    }

    @Test fun researchSourcesAreDeduplicatedAndBounded() {
        val urls = (1..12).joinToString("\n") { "https://www.wikidata.org/wiki/Q$it" }
        val result = ResearchSourcePolicy.verifiedUrls(urls + "\nhttps://www.wikidata.org/wiki/Q1")
        assertEquals(8, result.size)
        assertEquals(8, result.distinct().size)
    }
}
