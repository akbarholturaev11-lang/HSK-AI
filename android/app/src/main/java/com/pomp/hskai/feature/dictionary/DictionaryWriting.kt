package com.pomp.hskai.feature.dictionary

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompColors
import com.pomp.hskai.core.design.PompSpacing
import com.pomp.hskai.core.design.components.HskStageProgress
import com.pomp.hskai.core.design.components.LocalCardShell
import com.pomp.hskai.core.hanzi.CharacterStrokes
import com.pomp.hskai.data.repository.DictionaryWord
import com.pomp.hskai.domain.model.WritingTask
import com.pomp.hskai.feature.lesson.LessonWritingState
import com.pomp.hskai.feature.lesson.WritingCard

/**
 * Drawing a word's characters in the dictionary, the native twin of
 * `hsk-dictionary-writing.js` (owner, 2026-12-29).
 *
 * The cards are the lesson's own. Every character of the word is drawn along
 * its strokes; then the ones long enough are finished from a half, as a
 * lesson's recall card does. Nothing is graded, sent or stored.
 */
data class DictionaryWritingState(
    val deck: List<WritingTask>,
    val at: Int = 0,
    val card: LessonWritingState = LessonWritingState(deck.first()),
) {
    val isLast: Boolean get() = at == deck.lastIndex
    val progress: Float get() = (at + if (card.done) 1 else 0).toFloat() / deck.size

    // What the assistant is told about the card on the screen.
    val stage: Stage get() = if (card.task.recall) Stage.RECALL else Stage.TRACE
    val strokeIndex: Int get() = card.index
    val strokeCount: Int get() = card.task.outlines.size
    val totalMistakes: Int get() = card.refused

    fun judge(points: List<Offset>) = copy(card = card.judge(points))
    fun told() = copy(card = card.told())

    /** The next card; null after the last one. */
    fun next(): DictionaryWritingState? = if (isLast) null else copy(at = at + 1, card = LessonWritingState(deck[at + 1]))

    enum class Stage { TRACE, RECALL }

    companion object {
        /** A shorter character has no half worth finishing; the server's rule for a lesson. */
        const val RECALL_MIN_STROKES = 4

        /** Null when no character of the word has strokes to follow. */
        fun of(word: DictionaryWord, strokes: Map<String, CharacterStrokes>): DictionaryWritingState? {
            val drawable = strokes.filterValues { it.isNotEmpty() && it.medians.size == it.size && it.medians.all { line -> line.size > 1 } }
            fun task(char: String, data: CharacterStrokes, recall: Boolean) = WritingTask(
                recall = recall, char = char, hanzi = word.hanzi, pinyin = word.pinyin, meaning = word.meaning,
                given = if (recall) data.size / 2 else 0,
                outlines = data.outlines,
                medians = data.medians.map { line -> line.map { it.x to it.y } },
            )
            val deck = drawable.map { (char, data) -> task(char, data, recall = false) } +
                drawable.filterValues { it.size >= RECALL_MIN_STROKES }.map { (char, data) -> task(char, data, recall = true) }
            return deck.takeIf { it.isNotEmpty() }?.let(::DictionaryWritingState)
        }
    }
}

@Composable
internal fun DictionaryWritingScreen(
    writing: DictionaryWritingState,
    isAudioLoading: Boolean,
    onStroke: (List<Offset>) -> Unit,
    onNext: () -> Unit,
    onListen: () -> Unit,
    onClose: () -> Unit,
) {
    // The card has one look, whatever the lessons of this learner still use.
    CompositionLocalProvider(LocalCardShell provides true) {
        // Plain paper, as in a lesson: the dictionary's landscape would show through the card.
        Box(Modifier.fillMaxSize().background(PompColors.Paper)) {
            WritingCard(
                writing = writing.card,
                isAudioLoading = isAudioLoading,
                onStroke = onStroke,
                onSkip = onNext,
                onContinue = onNext,
                onPlayAudio = { onListen() },
                action = if (writing.isLast) stringResource(R.string.hsk_common_action_done) else null,
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().statusBarsPadding().padding(PompSpacing.Small),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconButton(onClick = onClose, modifier = Modifier.size(48.dp)) {
                        Icon(Icons.Filled.Close, stringResource(R.string.hsk_common_action_close), tint = PompColors.InkSecondary)
                    }
                    HskStageProgress(writing.progress, Modifier.weight(1f).padding(start = PompSpacing.Small, end = PompSpacing.Medium))
                }
            }
        }
    }
}
