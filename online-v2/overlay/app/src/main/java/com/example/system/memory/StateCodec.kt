package com.example.system.memory

import com.example.system.game.HunterState
import com.example.system.game.GameEngine
import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import java.time.LocalDate

object StateCodec {
    private val adapter=Moshi.Builder().addLast(KotlinJsonAdapterFactory()).build().adapter(HunterState::class.java).failOnUnknown()
    fun encode(state: HunterState): String = adapter.toJson(state)
    fun decode(text: String): HunterState {
        require(text.length<=8_000_000) { "Backup too large" }
        val s=adapter.fromJson(text) ?: error("Empty backup")
        require(s.version==1 && s.name.length in 1..40)
        require(s.goals.isNotEmpty() && s.goals.distinct()==s.goals && s.goals.all { it in GameEngine.goals })
        require(s.days.map { it.date }.distinct().size==s.days.size)
        val ids=mutableSetOf<String>()
        s.days.forEach { day ->
            val date=LocalDate.parse(day.date)
            require(day.quests.size<=5)
            day.quests.forEach { q ->
                require(ids.add(q.id) && q.goal in GameEngine.goals)
                require(q.period in setOf("daily","weekly","boss"))
                require(q.minutes in setOf(5,10,15))
                require(q.done == (q.completedOn!=null))
                q.completedOn?.let { completed ->
                    val finished=LocalDate.parse(completed)
                    require(finished>=date)
                    require(if(q.period=="daily")finished==date else GameEngine.week(finished)==GameEngine.week(date))
                }
                require(q.id==if(q.period=="daily") "$date:${q.goal}" else "${GameEngine.week(date)}:${q.period}")
            }
        }
        require(s.skills.distinct()==s.skills && s.skills.all { it in GameEngine.skillCosts })
        require(s.inventory.distinct()==s.inventory && s.inventory.all { it in GameEngine.itemCosts })
        require("Focus II" !in s.skills || "Focus I" in s.skills)
        require(GameEngine.balance(s)>=0)
        return s.copy(days=s.days.sortedBy { it.date })
    }
}
