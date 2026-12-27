package com.pomp.hskai.feature.course

import com.pomp.hskai.domain.model.PathStepKind
import com.pomp.hskai.feature.practice.DrillMode
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** A step between two lessons leads back to the path (openspec/changes/course-path-steps). */
class PathStepsTest {
    @Test fun onlyTheTwoDrillsOpenOverTheCourse() {
        assertEquals(
            mapOf(PathStepKind.RECOGNITION to DrillMode.RECOGNITION, PathStepKind.PRONUNCIATION to DrillMode.PRONUNCIATION),
            PathStepKind.entries.mapNotNull { kind -> kind.drill?.let { kind to it } }.toMap(),
        )
    }

    @Test fun aStepNeverLeavesTheLearnerOnTrenirovka() {
        val host = File("src/main/java/com/pomp/hskai/MainActivity.kt").readText()
        val open = host.substringAfter("fun openPathStep(").substringBefore("LaunchedEffect(")
        assertTrue(open.contains("launchDrill(drill, PracticeEntry.PATH)"))
        // The mistakes and the AI call live on the tab of Trenirovka, and it remembers where they came from.
        val remembered = open.substringBefore("openVoiceCall(").substringBefore("openPracticeTab(")
        assertTrue(remembered.contains("toolFromPath = true"))
        // Each way out of them: the call's own, its spent allowance and the mistakes list.
        assertEquals(2, Regex("""\n +leaveTool\(\)\n""").findAll(host).count())
        assertTrue(host.contains("onMistakesLeft = ::leaveTool"))
    }
}
