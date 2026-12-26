package com.pomp.hskai.feature.stories

import com.pomp.hskai.data.api.AndroidHintDto
import com.pomp.hskai.domain.model.Training
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** Who sees the window «new section»: the server chooses, the phone only looks whether there is something to open. */
class StoriesNewsRuleTest {
    private val hints = Json.decodeFromString<List<AndroidHintDto>>(
        """[{"key":"hint_section_course","title":"Kurs","body":"b","section":"course"},
            {"key":"hint_new_stories","section":"stories","title":"Yangi bo‘lim: Lenta","body":"b","image":"https://media.hskai.app/a/1.webp","action":"Sinab ko‘rish"}]""",
    )

    @Test
    fun `it comes with a film to open`() {
        val news = hints.storiesNews(Training(stories = 1))
        assertEquals("Sinab ko‘rish", news?.action)
        assertEquals("https://media.hskai.app/a/1.webp", news?.image)
        assertEquals("", hints.first().image)
    }

    @Test
    fun `it does not come without Lenta, without a film, after Lenta was found, or unasked`() {
        assertNull(hints.storiesNews(null))
        assertNull(hints.storiesNews(Training(stories = 0)))
        assertNull(hints.storiesNews(Training(stories = 1), found = true))
        assertNull(hints.take(1).storiesNews(Training(stories = 1)))
    }
}
