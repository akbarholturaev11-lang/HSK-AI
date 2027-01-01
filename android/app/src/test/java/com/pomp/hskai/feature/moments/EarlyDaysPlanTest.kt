package com.pomp.hskai.feature.moments

import com.pomp.hskai.data.api.CourseMomentDto
import com.pomp.hskai.data.api.CourseProgressDto
import kotlinx.serialization.decodeFromString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * The two questions of the course home (openspec/changes/early-days-retention),
 * read the way the server writes them (`course_year_review.first_lesson_offer`
 * and `year_goal_offer`) and drawn by the web's rules.
 */
class EarlyDaysPlanTest {
    /** The app's own settings (`HskAiApplication`). */
    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false }
    private val today = "2027-01-03"

    private fun moment(body: String): CourseMomentDto =
        json.decodeFromString<CourseProgressDto>("""{"moment":$body}""").moment!!

    private fun left(choices: String, start: String = """"starter":false,"lesson":2""") = moment(
        """{"kind":"first_lesson","key":"first-lesson:2027-01-03",$start,"choices":$choices}""",
    )

    private val goal = """{"kind":"year_goal","key":"year-goal:2027","year":2027,"current":10,"choices":[5,10,15,20,30]}"""

    @Test
    fun theServersQuestionAboutALeftLessonKeepsItsAnswers() {
        val asked = EarlyDaysPlan.left(left("""[{"action":"done"},{"action":"easier","level":"hsk1"},{"action":"harder","levels":["hsk3","hsk4"]}]"""))!!
        assertEquals(LeftLesson("first-lesson:2027-01-03", false, 2, EasierStart.Level("hsk1"), listOf("hsk3", "hsk4")), asked)
    }

    @Test
    fun aBeginnerOfStarterZeroIsNotOfferedSomethingEasier() {
        val asked = EarlyDaysPlan.left(left("""[{"action":"done"},{"action":"harder","levels":["hsk1","hsk2"]}]""", """"starter":true"""))!!
        assertTrue(asked.starter)
        assertNull(asked.easier)
        assertEquals(listOf("hsk1", "hsk2"), asked.harder)
        assertEquals(
            EasierStart.Starter,
            EarlyDaysPlan.left(left("""[{"action":"done"},{"action":"easier","starter":true}]"""))!!.easier,
        )
    }

    @Test
    fun anAnswerThisVersionCannotDrawIsLeftOutAndABrokenQuestionIsNotAsked() {
        val asked = EarlyDaysPlan.left(left("""[{"action":"done"},{"action":"easier","level":"../x"},{"action":"harder","levels":["hsk2",7]},{"action":"call"},3]"""))!!
        assertNull(asked.easier)
        assertEquals(emptyList<String>(), asked.harder)
        assertNull(EarlyDaysPlan.left(left("""[{"action":"easier","level":"hsk1"}]""")))
        assertNull(EarlyDaysPlan.left(left("""[{"action":"done"}]""", """"starter":false""")))
        assertNull(EarlyDaysPlan.left(left("""[{"action":"done"}]""").copy(key = "first-lesson:soon")))
        assertNull(EarlyDaysPlan.left(null))
    }

    @Test
    fun theGoalTakesItsYearAndItsMinutesFromTheServer() {
        assertEquals(YearGoal("year-goal:2027", "2027", listOf(5, 10, 15, 20, 30), 10), EarlyDaysPlan.goal(moment(goal)))
        // Minutes that are not among the choices are nobody's choice yet.
        assertNull(EarlyDaysPlan.goal(moment(goal).copy(current = 7))!!.current)
        assertNull(EarlyDaysPlan.goal(moment(goal).copy(key = "year-goal:next")))
        assertNull(EarlyDaysPlan.goal(moment(goal.replace("[5,10,15,20,30]", "[]"))))
        assertNull(EarlyDaysPlan.goal(moment(goal.replace("[5,10,15,20,30]", "[0,10]"))))
        assertEquals(listOf(10), EarlyDaysPlan.goal(moment(goal.replace("[5,10,15,20,30]", "[\"5\",10,{}]")))!!.choices)
    }

    @Test
    fun anUnknownMomentAndAnOlderServerAskNothing() {
        val turn = HomeTurn()
        val later = moment("""{"kind":"something_new","key":"new:1","choices":{"a":1}}""".replace("""{"a":1}""", "[[1],null]"))
        assertNull(EarlyDaysPlan.due(later, emptySet(), turn, 1L, today))
        assertNull(EarlyDaysPlan.due(null, emptySet(), turn, 1L, today))
        val ignite = moment("""{"kind":"ignite","key":"ignite:2027-01-03","to":1}""")
        assertEquals(emptyList<Any>(), ignite.choices)
        assertNull(EarlyDaysPlan.due(ignite, emptySet(), turn, 1L, today))
    }

    @Test
    fun theQuestionsOfThisChangeAreNoOtherMoment() {
        listOf(moment(goal), left("""[{"action":"done"}]""")).forEach { asked ->
            assertNull(
                StreakMoments.idle(
                    moment = asked, handled = emptySet(), weekStart = null, activityDates = emptyList(),
                    localDate = today, keptDays = emptyList(), journey = null,
                ),
            )
            assertNull(YearReviewPlan.offered(asked, emptySet()))
            assertNull(RecapPlan.offered(asked, emptySet()))
        }
    }

    @Test
    fun aLearnerWhoCameForSomethingOrJustLeftALessonIsNotAsked() {
        val asked = left("""[{"action":"done"}]""")
        val turn = HomeTurn()
        assertEquals("first-lesson:2027-01-03", EarlyDaysPlan.due(asked, emptySet(), turn, 7L, today)?.key)
        assertNull(EarlyDaysPlan.due(asked, setOf(asked.key), turn, 7L, today))
        turn.named = today
        assertNull(EarlyDaysPlan.due(asked, emptySet(), turn, 7L, today))
        turn.named = "2027-01-02"
        turn.spent = 7L
        assertNull(EarlyDaysPlan.due(asked, emptySet(), turn, 7L, today))
        assertEquals(asked.key, EarlyDaysPlan.due(asked, emptySet(), turn, 8L, today)?.key)
    }

    @Test
    fun theGoalWaitsForAnotherDayAfterAnyOtherMoment() {
        val turn = HomeTurn()
        turn.named = today
        turn.spent = 7L
        assertEquals("year-goal:2027", EarlyDaysPlan.due(moment(goal), emptySet(), turn, 7L, today)?.key)
        turn.busy = today
        assertNull(EarlyDaysPlan.due(moment(goal), emptySet(), turn, 8L, today))
        turn.busy = "2027-01-02"
        assertEquals("year-goal:2027", EarlyDaysPlan.due(moment(goal), emptySet(), turn, 8L, today)?.key)
    }
}
