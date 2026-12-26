package com.pomp.hskai.feature.stories

import androidx.activity.ComponentActivity
import androidx.compose.ui.test.assertHeightIsAtLeast
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertWidthIsAtLeast
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompHskAiTheme
import com.pomp.hskai.data.api.AndroidHintDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** The window that shows Lenta as a new section. */
@RunWith(AndroidJUnit4::class)
class StoriesNewsTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    private val news = AndroidHintDto(
        key = STORIES_NEWS, section = "stories", title = "Yangi bo‘lim: Lenta", action = "Sinab ko‘rish",
        body = "Qisqa serial videolar bilan xitoycha o‘rganing.", image = "https://media.hskai.app/fire-mountain/1.webp",
    )
    private val done = mutableListOf<String>()

    private fun show() = compose.setContent {
        PompHskAiTheme { StoriesNewsDialog(news, onTry = { done += "try" }, onDismiss = { done += "close" }) }
    }

    @Test fun itSaysWhatIsNewAndItsLastButtonOpensIt() {
        show()
        compose.onNodeWithText(news.title).assertIsDisplayed()
        compose.onNodeWithText(news.body).assertIsDisplayed()
        val card = compose.onNodeWithTag("stories-news").getUnclippedBoundsInRoot()
        val button = compose.onNodeWithText(news.action).assertIsDisplayed().getUnclippedBoundsInRoot()
        assertTrue("the button is last", card.bottom - button.bottom < 48.dp && button.top > card.top)
        compose.onNodeWithText(news.action).performClick()
        assertEquals(listOf("try"), done)
    }

    @Test fun itCanBeClosed() {
        show()
        val close = InstrumentationRegistry.getInstrumentation().targetContext.getString(R.string.hsk_common_action_close)
        compose.onNodeWithContentDescription(close).assertWidthIsAtLeast(44.dp).assertHeightIsAtLeast(44.dp).performClick()
        assertEquals(listOf("close"), done)
    }
}
