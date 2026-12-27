package com.pomp.hskai.feature.feedback

import androidx.compose.ui.platform.ViewRootForTest
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompHskAiTheme
import com.pomp.hskai.core.testing.standingKeyboardTop
import org.junit.Rule
import org.junit.Test
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue

class ActivityFeedbackDialogTest {
    @get:Rule val compose = createComposeRule()
    @Test fun canonicalPaidQuestionHasOneHeadingAndNativeAnswer() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        var answer=""
        val prompt=ActivityFeedbackPrompt(7,paid=true,choices=FeedbackChoices(paid=listOf(FeedbackOption("useful","Useful"))))
        compose.setContent { PompHskAiTheme { ActivityFeedbackDialog(ActivityFeedbackState(prompt=prompt),
            onAnswer={answer=it},onNext={},onBack={},onClose={}) } }
        compose.onAllNodesWithText(context.getString(R.string.hsk_course_pwa_feedback_paid_q)).assertCountEquals(1)
        compose.onNodeWithText("Useful").performClick()
        assertEquals("useful",answer)
        compose.onNodeWithText(context.getString(R.string.hsk_course_pwa_feedback_liked_q)).assertDoesNotExist()
    }
    @Test fun aQuestionAboutLentaComesWithItsOwnWords() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val prompt = ActivityFeedbackPrompt(10, questions = FeedbackOwnQuestions("What is good in Lenta?", "What is bad in Lenta?"),
            choices = FeedbackChoices(liked = listOf(FeedbackOption("story", "Story")), disliked = listOf(FeedbackOption("fast", "Fast"))))
        val state = androidx.compose.runtime.mutableStateOf(ActivityFeedbackState(prompt = prompt))
        val close = context.getString(R.string.hsk_course_later)
        val back = context.getString(R.string.hsk_common_action_back)
        compose.setContent { PompHskAiTheme { ActivityFeedbackDialog(state.value, onAnswer = {}, onNext = {}, onBack = {}, onClose = {}) } }
        compose.onNodeWithText("What is good in Lenta?").assertIsDisplayed()
        compose.onNodeWithContentDescription(close).assertIsDisplayed()
        compose.onNodeWithContentDescription(back).assertDoesNotExist()
        state.value = ActivityFeedbackState(prompt = prompt, draft = mapOf("liked_code" to "story"), step = 1)
        compose.onNodeWithText("What is bad in Lenta?").assertIsDisplayed()
        // One way out in the header, never both.
        compose.onNodeWithContentDescription(back).assertIsDisplayed()
        compose.onNodeWithContentDescription(close).assertDoesNotExist()
        compose.onNodeWithText(context.getString(R.string.hsk_course_pwa_feedback_disliked_q)).assertDoesNotExist()
    }
    @Test fun rewardIsVisibleAndHeaderCloseDismissesWithoutExtraButtons() {
        var dismissed = false
        val prompt = ActivityFeedbackPrompt(9, choices = FeedbackChoices(
            liked = listOf(FeedbackOption("other","Other"))),
            reward_hint = "30 minutes Pro", dismiss_label = "Not now")
        compose.setContent { PompHskAiTheme { ActivityFeedbackDialog(ActivityFeedbackState(prompt=prompt),
            onAnswer={},onNext={},onBack={},onClose={dismissed=true}) } }
        compose.onNodeWithText("30 minutes Pro").assertIsDisplayed()
        compose.onNodeWithText("Other").assertIsDisplayed()
        compose.onNodeWithText("Not now").assertDoesNotExist()
        compose.onNodeWithContentDescription("Not now").performClick()
        assertEquals(true,dismissed)
    }
    @Test fun requiredCommentUsesHeaderBackAndSinglePrimaryAction() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        var backed = false
        val prompt=ActivityFeedbackPrompt(8,choices=FeedbackChoices(liked=listOf(FeedbackOption("other","Other"))))
        val cleanCommentHeading = context.getString(R.string.hsk_common_bot_releaseFeedback_commentButton)
            .replace(Regex("^[^\\p{L}\\p{N}]+"), "")
            .trim()
        compose.setContent { PompHskAiTheme { ActivityFeedbackDialog(ActivityFeedbackState(prompt=prompt,
            draft=mapOf("liked_code" to "other"),step=1),onAnswer={},onNext={},onBack={backed=true},onClose={}) } }
        compose.onAllNodesWithText(cleanCommentHeading).assertCountEquals(1)
        compose.onNodeWithContentDescription(context.getString(R.string.hsk_course_pwa_feedback_detail_q)).assertIsDisplayed()
        compose.onNodeWithText(context.getString(R.string.hsk_common_action_back)).assertDoesNotExist()
        compose.onNodeWithContentDescription(context.getString(R.string.hsk_common_action_back)).performClick()
        assertEquals(true, backed)
    }
    /** Enter writes a new line here, so a button behind the keyboard would leave no way on. */
    @Test fun theButtonStaysAboveTheKeyboard() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val state = androidx.compose.runtime.mutableStateOf(ActivityFeedbackState(step = 1, draft = mapOf("liked_code" to "other"),
            prompt = ActivityFeedbackPrompt(11, choices = FeedbackChoices(liked = listOf(FeedbackOption("other", "Other"))), reward_hint = "30 minutes Pro")))
        var next = 0
        compose.setContent { PompHskAiTheme { ActivityFeedbackDialog(state.value, onNext = { next++ }, onBack = {}, onClose = {},
            onAnswer = { state.value = state.value.copy(draft = state.value.draft + ("liked_other_text" to it)) }) } }
        val field = compose.onNodeWithContentDescription(context.getString(R.string.hsk_course_pwa_feedback_detail_q))
        field.performClick()
        field.performTextInput("yaxshi")
        val button = compose.onNodeWithText(context.getString(R.string.hsk_common_action_continue), ignoreCase = true)
        val page = (button.fetchSemanticsNode().root as ViewRootForTest).view
        fun low() = IntArray(2).also(page::getLocationOnScreen)[1] + button.fetchSemanticsNode().boundsInRoot.bottom
        val keyboard = standingKeyboardTop { compose.mainClock.advanceTimeByFrame(); compose.waitForIdle() }
        assumeTrue("a device with a keyboard of its own shows none", keyboard != null)
        assertTrue("the button ends at ${low()}, the keyboard begins at $keyboard", low() <= keyboard!!)
        // On a small phone the button must not take the last room from what is being written.
        val seen = field.fetchSemanticsNode().boundsInRoot.height / context.resources.displayMetrics.density
        assertTrue("only $seen dp of the field are seen", seen >= 40)
        button.performClick()
        assertEquals(1, next)
    }
}
