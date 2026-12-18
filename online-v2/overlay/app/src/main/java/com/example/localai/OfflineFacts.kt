package com.example.localai

import java.util.Locale

/** Small, reviewed explanations for common foundational questions.
 * This is deliberately narrow; it does not validate arbitrary model claims.
 */
object OfflineFacts {
    fun answer(question: String, previous: String? = null): String? {
        val q = question.lowercase(Locale.ROOT)
        val context = (q + " " + previous.orEmpty().lowercase(Locale.ROOT))
        if (!context.contains("moon") && !context.contains("lunar")) return null
        val phases = q.contains("phase")
        val eclipse = q.contains("eclipse")
        if (phases && eclipse) return "Moon phases happen because, as the Moon orbits Earth, we see different portions of its sunlit half. A lunar eclipse is different: Earth blocks sunlight from reaching the Moon. An eclipse needs a full Moon and close alignment with Earth's shadow, so most full Moons have no eclipse."
        if (eclipse && (q.contains("full moon") || q.contains("every") || q.contains("each")))
            return "No. A lunar eclipse can happen only at a full Moon, but not at every full Moon. The Moon's orbit is tilted relative to Earth's orbit, so it usually passes above or below Earth's shadow."
        if (phases && (q.contains("why") || q.contains("explain") || q.contains("cause") || q.contains("how")))
            return "The Moon has phases because it orbits Earth while the Sun lights half of it. As the angle changes, we see different portions of that sunlit half. Tonight, note the Moon's shape and where it is in the sky, then compare it over the next few nights."
        return null
    }
}
