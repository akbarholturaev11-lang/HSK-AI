package com.pomp.hskai.feature.stories

import androidx.annotation.StringRes
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.data.api.StoryCardDto
import com.pomp.hskai.data.api.StoryPartDto
import kotlinx.serialization.Serializable

/** What the learner has chosen under the three dots; it stays on the device. */
@Serializable
data class StoryLook(
    val pinyin: Boolean = true,
    val gloss: Boolean = true,
    val translation: Boolean = true,
    val slow: Boolean = false,
    /** The last part stood still here, so the next one begins with its light copy. */
    val light: Boolean = false,
)

/** What the phone says about its connection. */
data class StoryConnection(val online: Boolean = true, val saving: Boolean = false, val weak: Boolean = false)

enum class StoryMark { NEW, DUE, KNOWN }

data class StoriesUiState(
    /** The series, in the order of the first feed. */
    val series: List<StoryCardDto> = emptyList(),
    /** The series on the screen, also while its part is still on its way. */
    val card: StoryCardDto? = null,
    val part: StoryPartDto? = null,
    val loading: Boolean = false,
    val rolling: Boolean = false,
    /** The part is at its end: the sign over the picture plays it once more. */
    val ended: Boolean = false,
    /** It stands and waits for the picture. */
    val slow: Boolean = false,
    /** The film shows its own first picture; until then the poster is there. */
    val picture: Boolean = false,
    /** Back, stop and the three dots over the picture. */
    val buttons: Boolean = true,
    /** The line that is said now, and its word. */
    val line: Int = 0,
    val word: Int = -1,
    val panel: StoryPanel? = null,
    val sheet: StorySheet? = null,
    val marks: Map<String, StoryMark> = emptyMap(),
    val saved: Set<String> = emptySet(),
    val look: StoryLook = StoryLook(),
    /** Nothing for this learner's level yet. */
    val empty: Boolean = false,
    /** The switch was closed meanwhile: the old tabs come back. */
    val closed: Boolean = false,
) {
    val hasOther: Boolean get() = series.size > 1

    /** 1: the following series, -1: the one before; the last is followed by the first. */
    fun beside(step: Int): StoryCardDto? {
        val at = series.indexOfFirst { it.series == card?.series }
        return series.getOrNull(Math.floorMod(at + step, series.size.coerceAtLeast(1)))
    }

    fun mark(word: String): StoryMark = marks[word] ?: StoryMark.KNOWN
}

/** What stands over the text. */
sealed interface StoryPanel {
    data object Wait : StoryPanel

    data class Trouble(
        @StringRes val title: Int,
        val offline: Boolean,
        val other: Boolean,
        val again: () -> Unit,
    ) : StoryPanel

    /** The one question of a part. [right] comes from the server with the answer. */
    data class Check(
        val word: String,
        val options: List<String>,
        val right: Int,
        val chosen: Int? = null,
    ) : StoryPanel

    data class More(val next: Int?, val left: Int?) : StoryPanel

    data class Limit(val error: ApiError.LimitReached, val watched: Pair<String, Int>?) : StoryPanel
}

sealed interface StorySheet {
    data class Word(val word: String, val talk: StoryTalk) : StorySheet
    data class Line(val line: Int, val talk: StoryTalk) : StorySheet
    data object Settings : StorySheet
}

val StorySheet.talk: StoryTalk?
    get() = when (this) {
        is StorySheet.Word -> talk
        is StorySheet.Line -> talk
        StorySheet.Settings -> null
    }

/** Questions and answers of one sheet. */
data class StoryTalk(
    /** The ready questions that are not asked yet. */
    val ready: List<StoryReady> = emptyList(),
    val said: List<StorySaid> = emptyList(),
    val draft: String = "",
    val busy: Boolean = false,
)

sealed interface StoryReady {
    data object Remember : StoryReady
    data object Explain : StoryReady
    data class Asked(val question: String, val answer: String) : StoryReady
}

sealed interface StorySaid {
    data class Mine(val text: String) : StorySaid

    /** A ready question of a word, asked with a tap. */
    data class MineReady(val ready: StoryReady) : StorySaid
    data object Waiting : StorySaid
    data class Answer(val text: String) : StorySaid
    data object Failed : StorySaid
    data object Limit : StorySaid

    /** The parts and the story of every character. */
    data object Characters : StorySaid

    /** Help to remember with a small try that stays on the device. */
    data class Try(val options: List<String>, val chosen: Int? = null) : StorySaid
}

/** Everything the learner can do in Lenta. */
interface StoriesActions {
    fun touchPicture()
    fun playOrStop()

    /** A tap on a line, beside its words. */
    fun playFrom(line: Int)

    /** Another series: 1 the following one, -1 the one before. */
    fun other(step: Int = 1)
    fun openWord(word: String, line: Int)
    fun askLine()
    fun openSettings()
    fun closeSheet()

    fun say()
    fun keepWord()
    fun draft(text: String)
    fun askReady(ready: StoryReady)
    fun tryOption(option: Int)
    fun ask()

    fun changeLook(change: (StoryLook) -> StoryLook)
    fun choosePart(part: Int)

    fun answer(option: Int)
    fun next()
    fun again(panel: StoryPanel.Trouble)
    fun watchAgain()

    /** Pro came on at the limit. */
    fun opened()
}
