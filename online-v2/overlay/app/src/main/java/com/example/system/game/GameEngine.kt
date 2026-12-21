package com.example.system.game

import java.time.LocalDate
import java.time.DayOfWeek
import java.time.temporal.TemporalAdjusters

data class Quest(val id: String, val period: String, val goal: String, val minutes: Int, val done: Boolean = false, val completedOn: String? = null)
data class DayRecord(val date: String, val rest: Boolean = false, val quests: List<Quest> = emptyList())
data class HunterState(
    val version: Int = 1,
    val name: String = "Hunter",
    val goals: List<String> = listOf("study", "coding"),
    val days: List<DayRecord> = emptyList(),
    val skills: List<String> = emptyList(),
    val inventory: List<String> = emptyList(),
    val reminders: Boolean = false
)

/** All progression is derived from completed records. The model cannot award anything. */
object GameEngine {
    val goals = setOf("study", "coding", "wellbeing")
    val skillCosts = linkedMapOf("Focus I" to 10, "Focus II" to 20, "Planner" to 15, "Research I" to 15, "Research II" to 30, "Builder" to 20, "Discipline" to 25)
    val skillPrerequisites = mapOf("Focus II" to setOf("Focus I"), "Research II" to setOf("Research I"))
    val itemCosts = linkedMapOf("Blue badge" to 10, "Silver badge" to 25)
    fun week(date: LocalDate): String = date.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).toString()
    fun xp(q: Quest): Int = when(q.period) { "weekly" -> 40; "boss" -> 60; else -> q.minutes * 2 }
    fun coins(q: Quest): Int = when(q.period) { "weekly" -> 10; "boss" -> 15; else -> 3 }
    fun completed(s: HunterState) = s.days.flatMap { it.quests }.filter { it.done }
    fun totalXp(s: HunterState) = completed(s).sumOf { xp(it) }
    fun balance(s: HunterState) = completed(s).sumOf { coins(it) } - s.skills.sumOf { skillCosts.getValue(it) } - s.inventory.sumOf { itemCosts.getValue(it) }
    fun level(s: HunterState) = 1 + totalXp(s) / 100
    private fun levelRank(level: Int) = when(level) {
        in 1..4 -> "E"; in 5..9 -> "D"; in 10..19 -> "C"
        in 20..34 -> "B"; else -> "A"
    }

    // S requires 548 elapsed days and level 50. S+ requires level 60.
    // S++ requires level 70 and 730 full days after S+ became available.
    // Dates and XP derive only from completed quest records.
    fun rank(s: HunterState): String = rank(s, LocalDate.now())
    fun rank(s: HunterState, today: LocalDate): String {
        val currentLevel = level(s)
        if (currentLevel < 50) return levelRank(currentLevel)
        val start = s.days.map { LocalDate.parse(it.date) }.minOrNull() ?: return "A"
        val sDate = start.plusDays(548)
        if (today.isBefore(sDate)) return "A"
        if (currentLevel < 60) return "S"

        var earned = 0
        var level60Date: LocalDate? = null
        completed(s).filter { it.completedOn != null }
            .groupBy { it.completedOn!! }.toSortedMap().forEach { (day, quests) ->
                if (level60Date == null) {
                    earned += quests.sumOf { xp(it) }
                    if (earned >= 5900) level60Date = LocalDate.parse(day)
                }
            }
        val plusDate = maxOf(sDate, level60Date ?: return "S")
        if (today.isBefore(plusDate)) return "S"
        if (currentLevel < 70 || today.isBefore(plusDate.plusDays(730))) return "S+"
        return "S++"
    }
    fun stats(s: HunterState) = goals.associateWith { goal -> completed(s).filter { it.goal == goal }.sumOf { it.minutes } }
    fun titles(s: HunterState) = listOfNotNull("Awakened".takeIf { totalXp(s)>0 }, "Steady Learner".takeIf { completed(s).size>=10 }, "Boss Clear".takeIf { completed(s).any { it.period=="boss" } })

    fun difficulty(s: HunterState, today: LocalDate): Int {
        val first = s.days.firstOrNull()?.date ?: return 5
        val records = s.days.associateBy { it.date }
        var scheduled = 0
        var done = 0
        for (offset in 1L..14L) {
            val date = today.minusDays(offset).toString()
            if (date < first) continue
            val record = records[date]
            if (record?.rest == true) continue
            val daily = record?.quests?.filter { it.period=="daily" }
            scheduled += daily?.size ?: s.goals.size
            done += daily?.count { it.done } ?: 0
        }
        if (scheduled<6) return 5
        val rate = done.toDouble()/scheduled
        return if(rate>=0.85) 15 else if(rate>=0.6) 10 else 5
    }

    fun today(s: HunterState, date: LocalDate): HunterState {
        if(s.days.any { it.date==date.toString() }) return s
        val minutes=difficulty(s,date)
        val quests=s.goals.map { goal -> Quest("$date:$goal", "daily", goal, minutes) }.toMutableList()
        // One weekly and one boss quest per calendar week, never duplicated on reopening.
        if(s.days.none { week(LocalDate.parse(it.date))==week(date) }) {
            quests.add(Quest("${week(date)}:weekly", "weekly", s.goals.first(), 10))
            quests.add(Quest("${week(date)}:boss", "boss", s.goals.first(), 15))
        }
        return s.copy(days=(s.days+DayRecord(date.toString(),quests=quests)).sortedBy { it.date })
    }

    fun active(s: HunterState, date: LocalDate): List<Quest> {
        if(s.days.any { it.date==date.toString() && it.rest }) return emptyList()
        return s.days.flatMap { day -> day.quests.filter { q ->
            if(q.period=="daily") day.date==date.toString() && !day.rest
            else week(LocalDate.parse(day.date))==week(date)
        } }
    }

    fun finish(s: HunterState, id: String, date: LocalDate): HunterState {
        val q=active(s,date).firstOrNull { it.id==id } ?: return s
        if(q.done) return s
        // Boss milestone requires three completed daily quests this week.
        if(q.period=="boss" && s.days.filter { week(LocalDate.parse(it.date))==week(date) }
                .flatMap { it.quests }.count { it.done && it.period=="daily" }<3) return s
        return s.copy(days=s.days.map { day -> day.copy(quests=day.quests.map { if(it.id==id) it.copy(done=true,completedOn=date.toString()) else it }) })
    }

    fun rest(s: HunterState, date: LocalDate) = today(s,date).let { current -> current.copy(days=current.days.map {
        if(it.date==date.toString()) it.copy(rest=true) else it
    }) }

    fun streak(s: HunterState, date: LocalDate): Int {
        val byDate=s.days.associateBy { it.date }
        var day=date
        var count=0
        while(true) {
            val record=byDate[day.toString()]
            val done=record?.quests?.any { it.period=="daily" && it.done }==true
            if(done) count++
            else if(record?.rest!=true && day!=date) break
            day=day.minusDays(1)
            if(s.days.isEmpty() || day.toString()<s.days.first().date) break
        }
        return count
    }

    fun buy(s: HunterState, name: String, skill: Boolean): HunterState {
        val owned=if(skill)s.skills else s.inventory
        val cost=(if(skill)skillCosts else itemCosts)[name] ?: return s
        if(name in owned || balance(s)<cost || !skillPrerequisites[name].orEmpty().all { it in s.skills }) return s
        return if(skill)s.copy(skills=owned+name) else s.copy(inventory=owned+name)
    }

    fun description(q: Quest): String {
        val task=when(q.goal) {
            "coding" -> if(q.period=="boss") "Build a small example using what you learned" else "Practice a coding exercise"
            "wellbeing" -> "Reflect on your energy and plan a comfortable rest break"
            else -> if(q.period=="boss") "Explain a topic from memory and check your notes" else "Review your study notes"
        }
        return "${q.period.uppercase()} // $task (${q.minutes} min). Stop or rest whenever needed."
    }

    fun report(s: HunterState, end: LocalDate): String {
        val days=s.days.filter { it.date>=end.minusDays(6).toString() && it.date<=end.toString() }
        val quests=completed(s).filter { it.completedOn!=null && it.completedOn>=end.minusDays(6).toString() && it.completedOn<=end.toString() }
        return "LAST 7 DAYS // ${quests.size} completed • ${quests.sumOf { xp(it) }} XP • ${days.count { it.rest }} rest days. " +
            "Study ${quests.filter { it.goal=="study" }.sumOf { it.minutes }} min; coding ${quests.filter { it.goal=="coding" }.sumOf { it.minutes }} min."
    }

    /** Bounded, code-generated memory; old records stay in the local file. */
    fun memory(s: HunterState, date: LocalDate): String =
        "Goals: ${s.goals.joinToString()}. Level ${level(s)}, rank ${rank(s)}. " + report(s,date) + " Suggested duration ${difficulty(s,date)} minutes."
}
