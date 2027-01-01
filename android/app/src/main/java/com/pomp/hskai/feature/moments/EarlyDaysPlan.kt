package com.pomp.hskai.feature.moments

import com.pomp.hskai.data.api.CourseMomentDto
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.intOrNull

/**
 * The two questions of the course home (openspec/changes/early-days-retention),
 * decided the way `course-moments.js` decides them for the web hosts. The server
 * says who is asked, when and with which answers; here is only what can be drawn.
 */
internal sealed interface EarlyDays {
    val key: String
}

/** A left first lesson: go on, something easier, or "I know this". A missing answer is not drawn. */
internal data class LeftLesson(
    override val key: String,
    /** «Go on» opens Starter 0 instead of [lesson]. */
    val starter: Boolean,
    val lesson: Int,
    val easier: EasierStart?,
    val harder: List<String>,
) : EarlyDays

internal sealed interface EasierStart {
    data class Level(val level: String) : EasierStart
    data object Starter : EasierStart
}

/** Minutes a day for [year]; [current] are the learner's own. The year is the key's, never the phone's. */
internal data class YearGoal(
    override val key: String,
    val year: String,
    val choices: List<Int>,
    val current: Int?,
) : EarlyDays

/** A level the learner chose in the question, reported after the server changed it. */
data class LevelAnswer(val level: String, val key: String, val action: String)

/** What happened on the course home so far; the questions wait for their turn. */
internal class HomeTurn {
    /** The day the app was opened for something named: a reminder, a link, a friend, a widget. */
    var named: String? = null

    /** The day another moment was shown; the goal for the year then waits for another opening. */
    var busy: String? = null

    /** The map from before the learner left the course home; a lesson that was just left asks nothing. */
    var spent: Long? = null
}

internal object EarlyDaysPlan {
    private val LEFT = Regex("""^first-lesson:\d{4}-\d{2}-\d{2}$""")
    private val YEAR = Regex("""^year-goal:(\d{4})$""")
    private val LEVEL = Regex("""^n?hsk[1-9]$""")

    fun left(moment: CourseMomentDto?): LeftLesson? {
        if (moment == null || moment.kind != "first_lesson" || !LEFT.matches(moment.key)) return null
        val rows = moment.choices.filterIsInstance<JsonObject>().associateBy { it["action"].text() }
        val lesson = moment.lesson ?: 0
        if ("done" !in rows || !moment.starter && lesson < 1) return null
        val easier = rows["easier"]?.let { row ->
            val level = row["level"].text()
            when {
                (row["starter"] as? JsonPrimitive)?.booleanOrNull == true -> EasierStart.Starter
                level != null && LEVEL.matches(level) -> EasierStart.Level(level)
                else -> null
            }
        }
        val harder = (rows["harder"]?.get("levels") as? JsonArray).orEmpty().map { it.text() }
        return LeftLesson(
            key = moment.key, starter = moment.starter, lesson = lesson, easier = easier,
            harder = harder.filterNotNull().filter(LEVEL::matches).takeIf { it.size == harder.size }.orEmpty(),
        )
    }

    fun goal(moment: CourseMomentDto?): YearGoal? {
        if (moment == null || moment.kind != "year_goal") return null
        val year = YEAR.find(moment.key)?.groupValues?.get(1) ?: return null
        val choices = moment.choices.mapNotNull { (it as? JsonPrimitive)?.takeIf { value -> !value.isString }?.intOrNull }
        if (choices.isEmpty() || choices.any { it <= 0 }) return null
        return YearGoal(key = moment.key, year = year, choices = choices, current = moment.current?.takeIf { it in choices })
    }

    /** The question whose turn it is on an idle course home, or none. */
    fun due(moment: CourseMomentDto?, handled: Set<String>, turn: HomeTurn, mapAt: Long?, today: String): EarlyDays? {
        if (moment == null || moment.key in handled) return null
        left(moment)?.let { asked -> return asked.takeIf { turn.named != today && (mapAt == null || turn.spent != mapAt) } }
        return goal(moment)?.takeIf { turn.busy != today }
    }

    private fun JsonElement?.text(): String? = (this as? JsonPrimitive)?.takeIf { it.isString }?.contentOrNull
}
