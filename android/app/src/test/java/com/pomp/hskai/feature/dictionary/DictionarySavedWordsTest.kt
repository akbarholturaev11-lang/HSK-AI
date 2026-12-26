package com.pomp.hskai.feature.dictionary

import com.pomp.hskai.R
import com.pomp.hskai.core.audio.LessonAudioPlayer
import com.pomp.hskai.core.i18n.AppLanguage
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.api.AndroidCourseApi
import com.pomp.hskai.data.api.SavedWordNoteDto
import com.pomp.hskai.data.api.SavedWordsDto
import com.pomp.hskai.data.local.CourseMapDao
import com.pomp.hskai.data.local.DictionaryDao
import com.pomp.hskai.data.local.DictionaryMetaEntity
import com.pomp.hskai.data.local.DictionaryWordEntity
import com.pomp.hskai.data.repository.CourseRepository
import com.pomp.hskai.data.repository.DictionaryRepository
import com.pomp.hskai.data.repository.DictionaryWord
import com.pomp.hskai.data.repository.SavedWordsSource
import java.lang.reflect.Proxy
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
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

/** The star of Lenta in the dictionary: one list of the account, newest first, with names the dictionary does not have. */
@OptIn(ExperimentalCoroutinesApi::class)
class DictionarySavedWordsTest {
    private val dispatcher = StandardTestDispatcher()
    @Before fun setUp() { Dispatchers.setMain(dispatcher) }
    @After fun tearDown() { Dispatchers.resetMain() }

    private class Dao : DictionaryDao {
        val rows = listOf(
            DictionaryWordEntity("要", "yào", "yao", "kerak", "HSK2|N1", 0),
            DictionaryWordEntity("外卖", "wàimài", "waimai", "yetkazib berish", "N2", 1),
            DictionaryWordEntity("想", "xiǎng", "xiang", "xohlamoq", "HSK1|N1", 2),
        )
        override suspend fun meta() = DictionaryMetaEntity(version = "test", language = "uz")
        override suspend fun count() = rows.size
        override suspend fun all(limit: Int) = rows.take(limit)
        override suspend fun search(query: String, plain: String, limit: Int) = rows.filter { query in it.hanzi || plain in it.pinyinPlain }.take(limit)
        override suspend fun insertAll(words: List<DictionaryWordEntity>) = error("Unexpected cache mutation")
        override suspend fun setMeta(meta: DictionaryMetaEntity) = error("Unexpected cache mutation")
        override suspend fun clearWords() = error("Unexpected cache mutation")
        override suspend fun clearMeta() = error("Unexpected cache mutation")
    }

    private class Account : SavedWordsSource {
        val names = mapOf("阿明" to SavedWordNoteDto("Ā Míng", mapOf("uz" to "ism", "ru" to "имя")))
        var list: ApiResult<SavedWordsDto> = ApiResult.Success(SavedWordsDto(ok = true, saved = listOf("阿明", "想"), described = names))
        var kept: CompletableDeferred<ApiResult<SavedWordsDto>> = CompletableDeferred()
        val sent = mutableListOf<Pair<String, Boolean>>()
        override suspend fun savedWords() = list
        override suspend fun save(word: String, saved: Boolean): ApiResult<SavedWordsDto> { sent += word to saved; return kept.await() }
    }

    @Suppress("UNCHECKED_CAST")
    private inline fun <reified T> unused(): T = Proxy.newProxyInstance(
        T::class.java.classLoader, arrayOf(T::class.java),
    ) { _, method, _ -> error("Unexpected dependency: ${method.name}") } as T

    private val account = Account()

    private fun dictionary(): DictionaryViewModel {
        val api = unused<AndroidCourseApi>()
        val offline: suspend () -> ApiResult<String> = { ApiResult.Failure(ApiError.Offline) }
        return DictionaryViewModel(
            DictionaryRepository(api, offline, Dao()), CourseRepository(api, offline, unused<CourseMapDao>(), json = Json),
            object : LessonAudioPlayer {
                override suspend fun play(mp3: ByteArray, speed: Float) = Unit
                override fun release() = Unit
            },
            AppLanguage.UZBEK, savedWords = account,
        )
    }

    private fun DictionaryViewModel.names() = state.value.words.map { it.hanzi }

    @Test fun withoutLentaThereIsNoStar() = runTest(dispatcher) {
        val words = dictionary()
        words.syncSaved(open = false)
        advanceUntilIdle()
        assertNull(words.state.value.saved)
        words.toggleSavedOnly()
        assertFalse(words.state.value.savedOnly)
        words.syncSaved(open = true)
        advanceUntilIdle()
        assertEquals(listOf("阿明", "想"), words.state.value.saved)
        words.toggleSavedOnly()
        words.syncSaved(open = false)
        advanceUntilIdle()
        assertFalse(words.state.value.savedOnly)
        assertEquals(3, words.state.value.words.size)
    }

    @Test fun theFilterShowsTheAccountsOrderAndIgnoresTheLevel() = runTest(dispatcher) {
        val words = dictionary()
        words.syncSaved(open = true)
        words.setActiveCourseLevel("hsk2")
        advanceUntilIdle()
        assertEquals(listOf("要"), words.names())
        words.toggleSavedOnly()
        advanceUntilIdle()
        assertEquals(listOf("阿明", "想"), words.names())
        assertEquals("ism", words.state.value.words.first().meaning)
        words.onQueryChange("xiang")
        advanceUntilIdle()
        assertEquals(listOf("想"), words.names())
        words.onQueryChange("ism")
        advanceUntilIdle()
        assertEquals(listOf("阿明"), words.names())
        words.toggleSavedOnly()
        words.onQueryChange("")
        advanceUntilIdle()
        assertEquals("the chosen level is back", listOf("要"), words.names())
    }

    @Test fun theStarShowsAtOnceAndComesBackWhenItWasNotKept() = runTest(dispatcher) {
        val words = dictionary()
        words.syncSaved(open = true)
        advanceUntilIdle()
        words.openWord(DictionaryWord("要", "yào", "kerak", "HSK2|N1"))
        words.keepWord()
        assertEquals(listOf("要", "阿明", "想"), words.state.value.saved)
        runCurrent()
        account.kept.complete(ApiResult.Failure(ApiError.Server("saved_words_full", R.string.hsk_course_stories_full)))
        advanceUntilIdle()
        assertEquals(listOf("阿明", "想"), words.state.value.saved)
        assertEquals(R.string.hsk_course_stories_full, words.state.value.savedError?.messageRes)
        words.savedErrorShown()
        assertNull(words.state.value.savedError)
        assertEquals(listOf("要" to true), account.sent)
    }

    @Test fun anOlderListDoesNotTakeTheNewStarBack() = runTest(dispatcher) {
        val words = dictionary()
        words.syncSaved(open = true)
        advanceUntilIdle()
        words.openWord(DictionaryWord("想", "xiǎng", "xohlamoq", "HSK1|N1"))
        words.syncSaved(open = true)
        words.keepWord()
        runCurrent()
        assertEquals(listOf("阿明"), words.state.value.saved)
        account.kept.complete(ApiResult.Success(SavedWordsDto(ok = true, saved = listOf("阿明"), described = account.names)))
        advanceUntilIdle()
        assertEquals(listOf("阿明"), words.state.value.saved)
        assertEquals(listOf("想" to false), account.sent)
        assertTrue(words.state.value.savedError == null)
    }
}
