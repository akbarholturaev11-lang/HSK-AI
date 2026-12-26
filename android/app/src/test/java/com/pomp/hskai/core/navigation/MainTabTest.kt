package com.pomp.hskai.core.navigation

import com.pomp.hskai.core.diagnostics.DiagFeature
import com.pomp.hskai.data.api.CourseMapDto
import com.pomp.hskai.data.repository.CourseMapper
import com.pomp.hskai.domain.model.Training
import com.pomp.hskai.feature.training.wordsForm
import com.pomp.hskai.R
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** The two states of the tab bar: today's, and Lenta with Trenirovka (`course_training_hub`). */
class MainTabTest {
    private val json = Json { ignoreUnknownKeys = true }

    private fun map(body: String) = CourseMapper.toDomain(json.decodeFromString<CourseMapDto>(body))

    @Test
    fun `closed keeps today's five tabs and open changes two of them`() {
        assertEquals(listOf(MainTab.COURSE, MainTab.PRACTICE, MainTab.VOICE, MainTab.RATING, MainTab.PROFILE), MainTab.visible(training = false))
        assertEquals(listOf(MainTab.COURSE, MainTab.STORIES, MainTab.VOICE, MainTab.RATING, MainTab.PROFILE), MainTab.visible(training = true))
    }

    @Test
    fun `an old link to Practice or AI Voice opens Trenirovka`() {
        val practice = requireNotNull(AppDestination.Practice(PracticeTool.MISTAKES).toTab())
        assertEquals(MainTab.VOICE, practice.shown(training = true))
        assertEquals(MainTab.PRACTICE, practice.shown(training = false))
        assertEquals(MainTab.VOICE, AppDestination.Voice.toTab()?.shown(training = true))
    }

    @Test
    fun `a closed switch leads Lenta back to the course and keeps the other tabs`() {
        assertEquals(MainTab.COURSE, MainTab.STORIES.shown(training = false))
        listOf(MainTab.COURSE, MainTab.VOICE, MainTab.RATING, MainTab.PROFILE).forEach { tab ->
            listOf(true, false).forEach { assertEquals(tab, tab.shown(it)) }
        }
    }

    @Test
    fun `only the call has a raised button`() {
        assertEquals(listOf(MainTab.VOICE), MainTab.visible(training = false).filter { it.raised(training = false) })
        assertEquals(emptyList<MainTab>(), MainTab.visible(training = true).filter { it.raised(training = true) })
    }

    @Test
    fun `a crash in Lenta is told as Lenta`() = assertEquals(DiagFeature.STORY_SERIES, MainTab.STORIES.diagnosticFeature)

    @Test
    fun `the course map is the switch and carries the numbers`() {
        assertNull(map("{}").training)
        assertEquals(
            Training(stories = 2, recognition = 12, pronunciation = 0, mistakes = 41),
            map("""{"training":{"stories":2,"recognition":12,"mistakes":41,"later":true}}""").training,
        )
    }

    @Test
    fun `Russian counts words in its own three forms`() {
        val one = listOf(1, 21, 101)
        val few = listOf(2, 3, 4, 22, 104)
        val many = listOf(0, 5, 11, 12, 14, 20, 111)
        assertEquals(setOf(R.string.hsk_course_training_words_one), one.map(::wordsForm).toSet())
        assertEquals(setOf(R.string.hsk_course_training_words_few), few.map(::wordsForm).toSet())
        assertEquals(setOf(R.string.hsk_course_training_words_many), many.map(::wordsForm).toSet())
    }
}
