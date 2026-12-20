package com.example.localai

/**
 * Small in-memory research cache. Entries are keyed by the exact query,
 * expire after 24 hours, and are evicted least-recently-used to bound RAM.
 */
internal class ResearchCache(
    private val ttlMillis: Long = 24L * 60L * 60L * 1000L,
    private val maxEntries: Int = 8
) {
    private val entries = LinkedHashMap<String, Entry>(16, 0.75f, true)

    init {
        require(ttlMillis > 0L)
        require(maxEntries > 0)
    }

    fun get(key: String, now: Long): Pair<String, String>? {
        val entry = entries[key] ?: return null
        if (now < entry.savedAt || now - entry.savedAt >= ttlMillis) {
            entries.remove(key)
            return null
        }
        return entry.value
    }

    fun put(key: String, value: Pair<String, String>, now: Long) {
        entries[key] = Entry(now, value)
        while (entries.size > maxEntries) {
            val oldest = entries.entries.iterator()
            if (!oldest.hasNext()) break
            oldest.next()
            oldest.remove()
        }
    }

    fun clear() = entries.clear()

    private data class Entry(val savedAt: Long, val value: Pair<String, String>)
}
