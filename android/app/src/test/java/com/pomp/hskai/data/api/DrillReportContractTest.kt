package com.pomp.hskai.data.api

import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

/** `POST /api/v3/android/practice/report`: the end of an exercise ticks its step and the task of the plan. */
class DrillReportContractTest {
    // Match HskAiApplication.json, including its default encodeDefaults = false.
    private val json = Json { ignoreUnknownKeys = true }

    @Test fun theEndIsSentEvenWhenNothingElseIs() {
        val sent = json.encodeToString(DrillReportRequest(feature = "pronunciation", level = "hsk2", language = "uz", finished = true))
        assertEquals("""{"feature":"pronunciation","level":"hsk2","language":"uz","finished":true}""", sent)
    }

    @Test fun aReportWithoutTheEndSaysNothingAboutIt() {
        val sent = json.encodeToString(DrillReportRequest(feature = "recognition", results = listOf(DrillResultDto("好", true))))
        assertFalse(sent.contains("finished"))
    }
}
