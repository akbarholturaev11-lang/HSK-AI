package com.pomp.hskai.data.api

import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

class AndroidCourseMapRequestTest {
    /** Without it the server leaves out the steps and the video task, as for an app that cannot draw them. */
    @Test fun `the course screen says that it knows the steps between the lessons`() = runTest {
        val server = MockWebServer()
        server.start()
        try {
            val api = Retrofit.Builder().baseUrl(server.url("/"))
                .addConverterFactory(Json { ignoreUnknownKeys = true }.asConverterFactory("application/json".toMediaType()))
                .build().create(AndroidCourseApi::class.java)
            server.enqueue(MockResponse().setBody("""{"ok":true}"""))
            assertTrue(api.courseMap("Bearer synthetic", 300).body()!!.pathSteps.isEmpty())
            assertEquals("/api/v3/android/course/map?steps=1&tz=300", server.takeRequest().path)
        } finally { server.shutdown() }
    }
}
