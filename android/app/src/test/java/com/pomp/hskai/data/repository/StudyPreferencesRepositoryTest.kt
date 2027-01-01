package com.pomp.hskai.data.repository

import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.api.AndroidStudyPreferencesApi
import com.pomp.hskai.data.api.StudyPreferencesRequestDto
import com.pomp.hskai.data.api.StudyPreferencesResponseDto
import java.io.IOException
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.decodeFromString
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.Response

/** The promise for the new year: one request, and only the server's own answer counts as saved. */
class StudyPreferencesRepositoryTest {
    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false }
    private val sent = mutableListOf<StudyPreferencesRequestDto>()

    private fun repository(reply: () -> Response<StudyPreferencesResponseDto>) = StudyPreferencesRepository(
        api = object : AndroidStudyPreferencesApi {
            override suspend fun setStudyPreferences(authorization: String, body: StudyPreferencesRequestDto) =
                reply().also { sent += body }
        },
        accessToken = { ApiResult.Success("test-token") },
    )

    private fun saved(minutes: Int): Response<StudyPreferencesResponseDto> =
        Response.success(json.decodeFromString("""{"ok":true,"study_setup":{"daily_minutes":$minutes}}"""))

    @Test
    fun theMinutesAndTheAnswerTravelTogether() = runTest {
        assertTrue(repository { saved(15) }.promiseMinutes("year-goal:2027", 15))
        assertEquals(
            listOf("""{"daily_minutes":15,"moment":{"key":"year-goal:2027","action":"goal"}}"""),
            sent.map { json.encodeToString(it) },
        )
    }

    @Test
    fun aRefusedOrLostPromiseIsNotSaved() = runTest {
        assertFalse(repository { saved(10) }.promiseMinutes("year-goal:2027", 15))
        assertFalse(repository { Response.error(503, "{}".toResponseBody()) }.promiseMinutes("year-goal:2027", 15))
        assertFalse(repository { throw IOException("offline") }.promiseMinutes("year-goal:2027", 15))
    }
}
