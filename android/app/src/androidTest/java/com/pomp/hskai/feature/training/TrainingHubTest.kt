package com.pomp.hskai.feature.training

import androidx.compose.foundation.layout.size
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import androidx.activity.ComponentActivity
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompHskAiTheme
import com.pomp.hskai.core.navigation.MainScaffold
import com.pomp.hskai.core.navigation.MainTab
import com.pomp.hskai.core.testing.useSmallPhoneBars
import com.pomp.hskai.domain.model.Training
import com.pomp.hskai.feature.limit.LimitGate
import com.pomp.hskai.feature.practice.DrillMode
import com.pomp.hskai.feature.practice.PracticeRequest
import com.pomp.hskai.feature.practice.PracticeScreen
import com.pomp.hskai.feature.practice.PracticeSection
import com.pomp.hskai.feature.practice.PracticeUiState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Trenirovka: one tab with the call and every tool, which behave as they did in Practice. */
@RunWith(AndroidJUnit4::class)
class TrainingHubTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()
    private val context = InstrumentationRegistry.getInstrumentation().targetContext

    private val cards = listOf("voice", "dictionary", "test", "recognition", "pronunciation", "mistakes").map { "training-$it" }
    private val opened = mutableListOf<String>()
    private var training by mutableStateOf<Training?>(Training(stories = 1, recognition = 12, pronunciation = 0, mistakes = 140))
    private var request by mutableStateOf<PracticeRequest?>(null)

    private fun text(id: Int) = context.getString(id)

    /** The page as the app shows it: the hub in Practice's place, on the centre tab. */
    private fun show(offline: Boolean = false, locked: Boolean = false, modifier: Modifier = Modifier) = compose.setContent {
        PompHskAiTheme {
            androidx.compose.foundation.layout.Box(modifier) {
                MainScaffold(selectedTab = MainTab.PRACTICE.shown(training != null), onTabSelected = { opened += it.name }, training = training != null) { _, inside ->
                    PracticeScreen(
                        state = PracticeUiState(), level = "hsk1", language = "uz", limit = LimitGate(),
                        onOpenDictionary = { opened += "dictionary" },
                        onStartPractice = { _, _, _ -> }, onSelectPracticeOption = {}, onAdvancePractice = {}, onResetPractice = {},
                        onStartMistakeReview = {}, onAnswerReview = {}, onAdvanceReview = {}, onResetReview = {}, onSpeakReview = {},
                        onStartExam = {}, onSelectExamOption = {}, onAdvanceExam = {}, onResetExam = {},
                        onOpenDrill = { opened += if (it == DrillMode.RECOGNITION) "recognition" else "pronunciation" },
                        onSectionOpened = { opened += it.key },
                        request = request, onRequestConsumed = { request = null },
                        offline = offline, hsk30Locked = locked, onUnlockHsk30 = { opened += "unlock" },
                        hub = training?.let { today -> { open -> TrainingHub(today, onOpen = { if (it == PracticeSection.VOICE) opened += "voice" else open(it) }) } },
                        modifier = inside,
                    )
                }
            }
        }
    }

    private fun tap(card: String) = compose.onNodeWithTag("training-$card").performClick()

    @Test fun allSixCardsFitTheSmallestPhoneAboveTheTabs() {
        compose.activity.useSmallPhoneBars()
        show(modifier = Modifier.size(320.dp, 568.dp))
        val bar = compose.onNodeWithText(text(R.string.hsk_course_nav_stories)).getUnclippedBoundsInRoot().top
        val bounds = cards.map { compose.onNodeWithTag(it, useUnmergedTree = true).assertIsDisplayed().getUnclippedBoundsInRoot() }
        assertTrue("the last card is above the tabs", bounds.last().bottom < bar)
        bounds.forEach { assertTrue("large enough for a finger", it.bottom - it.top >= 48.dp) }
        assertTrue("one below another", bounds[0].bottom <= bounds[1].top && bounds[2].bottom <= bounds[3].top && bounds[4].bottom <= bounds[5].top)
    }

    @Test fun everyCardOpensItsTool() {
        show()
        listOf("voice", "dictionary", "recognition", "pronunciation").forEach(::tap)
        assertEquals(listOf("voice", "dictionary", "recognition", "pronunciation"), opened)
    }

    @Test fun numbersComeOnlyFromTheRecords() {
        show()
        compose.onNodeWithText(text(R.string.hsk_course_training_words_many).replace("{n}", "12"), useUnmergedTree = true).assertIsDisplayed()
        compose.onNodeWithText(text(R.string.hsk_course_training_items_other).replace("{n}", "99+"), useUnmergedTree = true).assertIsDisplayed()
        compose.onNodeWithText(text(R.string.hsk_course_training_words_many).replace("{n}", "0"), useUnmergedTree = true).assertDoesNotExist()
    }

    @Test fun leavingTheTestCentreAndTheMistakesReturnsToTrenirovka() {
        show()
        for (card in listOf("test", "mistakes")) {
            tap(card)
            compose.onNodeWithTag("training-hub").assertDoesNotExist()
            compose.runOnUiThread { compose.activity.onBackPressedDispatcher.onBackPressed() }
            compose.onNodeWithTag("training-hub").assertIsDisplayed()
        }
        assertEquals(listOf("tests", "mistakes"), opened)
    }

    @Test fun anOldLinkOpensTheToolItNames() {
        request = PracticeRequest.RECOGNITION
        show()
        compose.waitForIdle()
        assertEquals(listOf("recognition"), opened)
        compose.onNodeWithTag("training-hub").assertIsDisplayed()
    }

    @Test fun withoutANetworkTheDictionaryStillOpens() {
        show(offline = true)
        listOf("dictionary", "test", "recognition", "pronunciation", "mistakes").forEach(::tap)
        assertEquals(listOf("dictionary"), opened)
        compose.onNodeWithTag("training-hub").assertIsDisplayed()
    }

    @Test fun hsk30WithoutAccessClosesTheToolsAndNotTheTab() {
        show(locked = true)
        listOf("voice", "dictionary", "recognition").forEach(::tap)
        assertEquals(listOf("voice", "dictionary", "unlock"), opened)
    }

    @Test fun theSwitchChangesTheTabsAndGivesThemBack() {
        fun tab(id: Int) = compose.onNode(hasText(text(id)) and hasClickAction() and androidx.compose.ui.test.isSelectable())
        show()
        tab(R.string.hsk_course_nav_stories).assertIsDisplayed()
        tab(R.string.hsk_course_nav_training).assertIsDisplayed()
        tab(R.string.hsk_common_navigation_practice).assertDoesNotExist()
        // Trenirovka stands in the row like the others, without the raised red button of the call.
        val (lenta, hub, rating) = listOf(R.string.hsk_course_nav_stories, R.string.hsk_course_nav_training, R.string.hsk_common_navigation_rating)
            .map { tab(it).fetchSemanticsNode().boundsInRoot }
        assertEquals(listOf(lenta.top, lenta.bottom, lenta.top, lenta.bottom), listOf(hub.top, hub.bottom, rating.top, rating.bottom))
        training = null
        compose.waitForIdle()
        tab(R.string.hsk_common_navigation_practice).assertIsDisplayed()
        tab(R.string.nav_ai).assertIsDisplayed()
        tab(R.string.hsk_course_nav_stories).assertDoesNotExist()
        compose.onNodeWithTag("training-hub").assertDoesNotExist()
    }

    @Test fun lentaWithoutASeriesHasAWayOn() {
        compose.setContent { PompHskAiTheme { NoStories(onOpenTraining = { opened += "training" }) } }
        compose.onNodeWithText(text(R.string.hsk_course_stories_none)).assertIsDisplayed()
        compose.onNodeWithText(text(R.string.hsk_course_nav_training)).performClick()
        assertEquals(listOf("training"), opened)
    }
}
