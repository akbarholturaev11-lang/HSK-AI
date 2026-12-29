package com.pomp.hskai.feature.dictionary

import androidx.compose.ui.geometry.Offset
import com.pomp.hskai.core.audio.LessonAudioPlayer
import com.pomp.hskai.core.hanzi.CharacterStrokes
import com.pomp.hskai.core.i18n.AppLanguage
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.api.AndroidCourseApi
import com.pomp.hskai.data.api.StrokeDataDto
import com.pomp.hskai.data.local.CourseMapDao
import com.pomp.hskai.data.local.DictionaryDao
import com.pomp.hskai.data.local.DictionaryMetaEntity
import com.pomp.hskai.data.repository.CourseRepository
import com.pomp.hskai.data.repository.DictionaryRepository
import com.pomp.hskai.data.repository.DictionaryWord
import com.pomp.hskai.feature.lesson.LessonWritingState
import java.lang.reflect.Proxy
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import kotlinx.serialization.json.Json
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import retrofit2.Response

/** The deck the dictionary makes of a word; the card's own rules are in LessonWritingTest. */
@OptIn(ExperimentalCoroutinesApi::class)
class DictionaryWritingTest {
    private val dispatcher = StandardTestDispatcher()
    @Before fun setUp() { Dispatchers.setMain(dispatcher) }
    @After fun tearDown() { Dispatchers.resetMain() }

    private val word = DictionaryWord("人不人", "rén bù rén", "sinov; ikkinchi", "HSK1")

    /** Parallel strokes across the square, from the top down. */
    private fun strokes(count: Int) = CharacterStrokes(
        outlines = List(count) { "M 100 ${800 - it * 150} L 900 ${800 - it * 150} Z" },
        medians = List(count) { y -> List(3) { Offset(100f + 400f * it, 800f - y * 150f) } },
    )

    private fun DictionaryWritingState.draw(): DictionaryWritingState {
        var state = this
        while (!state.card.done) state = state.judge(state.card.task.medians[state.card.index].map { Offset(it.first, it.second) })
        return state
    }

    @Test
    fun `every character is followed first and then the longer ones are finished from a half`() {
        val state = requireNotNull(DictionaryWritingState.of(word, linkedMapOf("人" to strokes(2), "不" to strokes(4))))
        assertEquals(listOf(Triple("人", false, 0), Triple("不", false, 0), Triple("不", true, 2)), state.deck.map { Triple(it.char, it.recall, it.given) })
        assertTrue(state.deck.all { it.hanzi == "人不人" && it.pinyin == "rén bù rén" && it.meaning == "sinov; ikkinchi" })
    }

    @Test
    fun `the deck runs to its end and the bar with it`() {
        var state = requireNotNull(DictionaryWritingState.of(word, linkedMapOf("人" to strokes(2), "不" to strokes(4))))
        assertEquals(0f, state.progress, 0f)
        repeat(2) {
            assertFalse(state.isLast)
            state = state.draw()
            assertEquals((it + 1) / 3f, state.progress, 1e-6f)
            state = requireNotNull(state.next())
            assertEquals(state.card.task.given, state.card.index)
        }
        assertTrue(state.isLast)
        assertEquals(1f, state.draw().progress, 0f)
        assertNull(state.draw().next())
    }

    @Test
    fun `after three wrong tries the card shows the stroke and goes on`() {
        var state = requireNotNull(DictionaryWritingState.of(word, mapOf("人" to strokes(2))))
        val wrong = listOf(Offset(500f, -80f), Offset(520f, 40f))
        repeat(LessonWritingState.TRIES) { state = state.judge(wrong) }
        assertTrue(state.card.telling)
        state = state.told()
        assertEquals(1, state.card.index)
        assertEquals(1, state.card.shown)
    }

    @Test
    fun `the word on the screen is drawn whole and closing it takes the practice along`() = runTest(dispatcher) {
        val asked = mutableListOf<String>()
        val model = dictionary(asked)
        advanceUntilIdle()
        model.openWord(DictionaryWord("外卖卖", "wàimàimài", "yetkazib berish", "N2"))
        advanceUntilIdle()
        model.startWriting()
        advanceUntilIdle()
        // One request a character, and a repeated one is drawn once.
        assertEquals(listOf("外", "卖"), asked)
        assertEquals(listOf("外", "卖", "外", "卖"), model.state.value.writing?.deck?.map { it.char })

        repeat(LessonWritingState.TRIES) { model.drawWritingStroke(listOf(Offset(500f, -80f), Offset(520f, 40f))) }
        assertTrue(model.state.value.writing?.card?.telling == true)
        advanceTimeBy(LessonWritingState.REVEAL_MILLIS + 1)
        assertEquals(1, model.state.value.writing?.card?.index)

        repeat(4) { model.writeNext() }
        assertNull(model.state.value.writing)
        assertEquals("外卖卖", model.state.value.selectedWord?.hanzi)

        // Closed while the other characters are still on their way.
        model.startWriting()
        model.closeWord()
        advanceUntilIdle()
        assertNull(model.state.value.writing)
    }

    @Suppress("UNCHECKED_CAST")
    private inline fun <reified T> stub(crossinline answer: (String, List<Any?>) -> Any?): T = Proxy.newProxyInstance(
        T::class.java.classLoader, arrayOf(T::class.java),
    ) { _, method, args -> answer(method.name, args?.toList().orEmpty()) } as T

    private fun dictionary(asked: MutableList<String>): DictionaryViewModel {
        val data = strokes(4)
        val api = stub<AndroidCourseApi> { name, args ->
            check(name == "stroke") { name }
            asked += args[1] as String
            Response.success(StrokeDataDto(data.outlines, data.medians.map { line -> line.map { listOf(it.x, it.y) } }))
        }
        val dao = stub<DictionaryDao> { name, _ ->
            when (name) {
                "meta" -> DictionaryMetaEntity(version = "test", language = "uz")
                "count" -> 0
                "all", "search" -> emptyList<Any>()
                else -> error(name)
            }
        }
        return DictionaryViewModel(
            DictionaryRepository(api, { ApiResult.Failure(ApiError.Offline) }, dao),
            CourseRepository(api, { ApiResult.Success("access-1") }, stub<CourseMapDao> { name, _ -> error(name) }, json = Json, ioDispatcher = dispatcher),
            object : LessonAudioPlayer {
                override suspend fun play(mp3: ByteArray, speed: Float) = Unit
                override fun release() = Unit
            },
            AppLanguage.UZBEK,
        )
    }

    @Test
    fun `a character without a centre line is left out, a word without any has no deck`() {
        val bare = strokes(3).copy(medians = emptyList())
        assertEquals(listOf("人"), DictionaryWritingState.of(word, linkedMapOf("人" to strokes(2), "不" to bare))?.deck?.map { it.char })
        assertNull(DictionaryWritingState.of(word, mapOf("不" to bare)))
        assertNull(DictionaryWritingState.of(word, emptyMap()))
    }
}
