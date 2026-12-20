package com.example.localai

import java.util.Locale

/** Small, reviewed explanations for common foundational questions.
 * This is deliberately narrow; it does not validate arbitrary model claims.
 */
object OfflineFacts {
    fun answer(question: String, previous: String? = null): String? {
        val q = question.lowercase(Locale.ROOT)
        if (q.contains("season") && q.contains("earth") && (q.contains("why") || q.contains("sun")))
            return "Earth's seasons come mainly from its tilted axis: each hemisphere gets more direct sunlight and longer days during its summer. Earth is not generally closer to the Sun during summer; the hemispheres have opposite seasons."
        if ((q.contains("moon") || q.contains("lunar")) && (q.contains("own light") || q.contains("make its own light") || q.contains("makes its own light")))
            return "No. The Moon does not produce its own visible light; it reflects sunlight. Its changing position around Earth makes us see different portions of its sunlit half."
        if (q.contains("metal") && q.contains("spoon") && q.contains("wood") && q.contains("cold"))
            return "At the same room temperature, metal feels colder because it conducts heat away from your hand faster than wood does. The spoon is not actually at a lower temperature."
        val context = (q + " " + previous.orEmpty().lowercase(Locale.ROOT))
        if (!context.contains("moon") && !context.contains("lunar")) return null
        val phases = q.contains("phase")
        val eclipse = q.contains("eclipse")
        if (phases && eclipse) return "Moon phases happen because, as the Moon orbits Earth, we see different portions of its sunlit half. A lunar eclipse occurs only at full Moon when Earth blocks sunlight and the Moon aligns with Earth's shadow, so most full Moons have no eclipse."
        if (eclipse && (q.contains("full moon") || q.contains("every") || q.contains("each")))
            return "No. A lunar eclipse can happen only at a full Moon, but not at every full Moon. The Moon's orbit is tilted relative to Earth's orbit, so it usually passes above or below Earth's shadow."
        if (phases && (q.contains("why") || q.contains("explain") || q.contains("cause") || q.contains("how")))
            return "The Moon has phases because it orbits Earth while the Sun lights half of it. As the angle changes, we see different portions of that sunlit half. Tonight, note the Moon's shape and where it is in the sky, then compare it over the next few nights."
        return null
    }
}
