package com.pomp.hskai.feature.training

import androidx.annotation.StringRes
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Phone
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompColors
import com.pomp.hskai.core.design.components.HskSectionTitle
import com.pomp.hskai.core.navigation.LocalMainBottomInset
import com.pomp.hskai.core.navigation.NavIcons
import com.pomp.hskai.domain.model.Training
import com.pomp.hskai.feature.practice.PracticeSection
import com.pomp.hskai.feature.voice.VoiceV8HomeOrb

/**
 * Trenirovka: the voice call and every practice tool on one tab, the native twin of `course-training.js`.
 *
 * Small and calm (owner, 2026-12-27): only the call is dark, everything else is a
 * plain card and the drawings are the colour. The six cards fit without scrolling
 * from 320×568 up; larger letters may make the page scroll instead of cutting them.
 * The tools, their limits and their results are the ones Practice and AI Voice have.
 */
@Composable
fun TrainingHub(training: Training, onOpen: (PracticeSection) -> Unit, modifier: Modifier = Modifier) {
    val covered = LocalMainBottomInset.current
    BoxWithConstraints(modifier.fillMaxSize().testTag("training-hub")) {
        val across = maxWidth
        val free = maxHeight - covered
        val wide = across >= 640.dp && across > maxHeight
        val k = minOf(across.value / 390f, free.value / PAGE).coerceIn(0.69f, 1.12f)
        fun dp(value: Int, atLeast: Int = 0): Dp = maxOf(value * k, atLeast.toFloat()).dp
        val voice: @Composable (Modifier) -> Unit = { VoiceCard(it, ::dp, wide) { onOpen(PracticeSection.VOICE) } }
        val pair: @Composable (Modifier) -> Unit = { shape ->
            Row(shape, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                BigCard(TrainingSign.DICTIONARY, R.string.hsk_course_training_dict, Modifier.weight(1f).fillMaxHeight(), ::dp) { onOpen(PracticeSection.DICTIONARY) }
                BigCard(TrainingSign.TEST, R.string.hsk_course_training_test, Modifier.weight(1f).fillMaxHeight(), ::dp) { onOpen(PracticeSection.TESTS) }
            }
        }
        val rows = listOf(
            RowSpec(TrainingSign.RECOGNITION, R.string.hsk_course_recog, waiting(training.recognition, words = true)) { onOpen(PracticeSection.RECOGNITION) },
            RowSpec(TrainingSign.PRONUNCIATION, R.string.hsk_course_training_pron, waiting(training.pronunciation, words = true)) { onOpen(PracticeSection.PRONUNCIATION) },
            RowSpec(TrainingSign.MISTAKES, R.string.hsk_course_mistakes, waiting(training.mistakes, words = false)) { onOpen(PracticeSection.MISTAKES) },
        )
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .padding(start = 16.dp, end = 16.dp, top = dp(14), bottom = dp(12) + covered),
        ) {
            HskSectionTitle(stringResource(R.string.hsk_course_nav_training), Modifier.padding(bottom = dp(12)))
            if (wide) {
                Row(Modifier.fillMaxWidth().height(maxOf(300.dp, free - dp(80))), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    voice(Modifier.weight(1.2f).fillMaxHeight())
                    Column(Modifier.weight(2f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        pair(Modifier.fillMaxWidth().weight(1f))
                        rows.forEach { ToolRow(it, Modifier.fillMaxWidth().weight(0.6f)) }
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    voice(Modifier.fillMaxWidth())
                    pair(Modifier.fillMaxWidth().height(IntrinsicSize.Min).heightIn(min = dp(84, 80)))
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        rows.forEach { ToolRow(it, Modifier.fillMaxWidth().heightIn(min = dp(58, 52))) }
                    }
                }
            }
        }
    }
}

/** The names of the cards grow with the phone's letters up to 1.6 times: beyond that a word would break inside its card. */
@Composable
private fun nameSize(): TextUnit = 16.sp * minOf(1f, 1.6f / LocalDensity.current.fontScale)

/** The height of the page at its design size: with less the cards shrink a little, to their smallest size. */
private const val PAGE = 600f

private val CardShape = RoundedCornerShape(18.dp)

private fun Modifier.card(onClick: () -> Unit) = clip(CardShape).background(PompColors.PaperRaised).border(1.dp, PompColors.Divider, CardShape)
    .clickable(role = Role.Button, onClick = onClick)

@Composable
private fun VoiceCard(modifier: Modifier, dp: (Int, Int) -> Dp, wide: Boolean, onClick: () -> Unit) {
    Box(modifier.clip(RoundedCornerShape(20.dp)).background(Color(0xFF0C0807)).clickable(role = Role.Button, onClick = onClick).testTag("training-voice")) {
        if (wide) {
            VoiceV8HomeOrb(Modifier.align(Alignment.Center).widthIn(max = 220.dp).fillMaxHeight(0.42f).aspectRatio(1f, matchHeightConstraintsFirst = true))
        } else {
            VoiceV8HomeOrb(Modifier.align(Alignment.CenterEnd).padding(end = 10.dp).size(dp(92, 84)))
        }
        Column(Modifier.padding(horizontal = 18.dp, vertical = 14.dp).then(if (wide) Modifier.fillMaxHeight() else Modifier.heightIn(min = dp(84, 88))),
            verticalArrangement = Arrangement.SpaceBetween) {
            Text(
                stringResource(R.string.hsk_course_training_voice), color = Color.White, fontSize = 19.sp, lineHeight = 22.sp,
                fontWeight = FontWeight.Bold, letterSpacing = (-0.2).sp, modifier = Modifier.fillMaxWidth(if (wide) 1f else 0.64f),
            )
            Row(
                Modifier.padding(top = 6.dp).background(Color(0xFFE04A40), RoundedCornerShape(18.dp)).heightIn(min = 36.dp).padding(horizontal = 14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(7.dp),
            ) {
                Icon(Icons.Filled.Phone, null, tint = Color.White, modifier = Modifier.size(17.dp))
                Text(stringResource(R.string.hsk_course_training_talk), color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
private fun BigCard(sign: TrainingSign, @StringRes name: Int, modifier: Modifier, dp: (Int, Int) -> Dp, onClick: () -> Unit) {
    Box(modifier.card(onClick).testTag("training-${sign.name.lowercase()}")) {
        TrainingArt(sign, Modifier.align(Alignment.BottomEnd).padding(end = dp(10, 0), bottom = dp(8, 0)).height(dp(52, 38)).aspectRatio(1.1f))
        Text(stringResource(name), color = PompColors.Ink, fontSize = nameSize(), lineHeight = nameSize() * 1.2f, fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(start = 14.dp, top = 14.dp, end = 14.dp, bottom = if (LocalDensity.current.fontScale > 1.3f) dp(56, 44) else 14.dp))
    }
}

private class RowSpec(val sign: TrainingSign, @StringRes val name: Int, val waits: String?, val onClick: () -> Unit)

@Composable
private fun ToolRow(row: RowSpec, modifier: Modifier) {
    Row(
        modifier.card(row.onClick).padding(start = 12.dp, end = 16.dp, top = 4.dp, bottom = 4.dp).semantics(mergeDescendants = true) {}
            .testTag("training-${row.sign.name.lowercase()}"),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        TrainingArt(row.sign, Modifier.height(38.dp).aspectRatio(1.1f))
        // With large letters the number stands under the name instead of taking its place.
        val under = LocalDensity.current.fontScale > 1.3f
        val waits: @Composable () -> Unit = {
            if (row.waits != null) Text(row.waits, color = PompColors.InkSecondary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
        }
        Column(Modifier.weight(1f).padding(horizontal = 12.dp)) {
            Text(stringResource(row.name), color = PompColors.Ink, fontSize = nameSize(), lineHeight = nameSize() * 1.2f, fontWeight = FontWeight.SemiBold)
            if (under) waits()
        }
        if (!under) waits()
    }
}

/** What waits today, from the learner's own records; nothing waiting shows nothing. */
@Composable
private fun waiting(count: Int, words: Boolean): String? {
    if (count < 1) return null
    val text = stringResource(if (words) wordsForm(count) else R.string.hsk_course_training_items_other)
    return text.replace("{n}", if (count > 99) "99+" else count.toString())
}

/** Russian has three forms; the Uzbek and Tajik texts are the same in all of them. */
@StringRes
internal fun wordsForm(count: Int): Int = when {
    count % 100 in 11..14 -> R.string.hsk_course_training_words_many
    count % 10 == 1 -> R.string.hsk_course_training_words_one
    count % 10 in 2..4 -> R.string.hsk_course_training_words_few
    else -> R.string.hsk_course_training_words_many
}

/** Lenta without a series for this learner: said, with a way on. */
@Composable
fun NoStories(onOpenTraining: () -> Unit, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxSize().padding(horizontal = 32.dp).padding(bottom = LocalMainBottomInset.current).testTag("stories-none"),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp, Alignment.CenterVertically)) {
        HskSectionTitle(stringResource(R.string.hsk_course_nav_stories))
        Icon(NavIcons.Reel, null, tint = PompColors.InkSecondary, modifier = Modifier.size(48.dp))
        Text(stringResource(R.string.hsk_course_stories_none), color = PompColors.Ink, fontSize = 17.sp, lineHeight = 24.sp, textAlign = TextAlign.Center)
        Box(
            Modifier.clip(RoundedCornerShape(24.dp)).background(PompColors.Cinnabar).clickable(role = Role.Button, onClick = onOpenTraining)
                .heightIn(min = 48.dp).padding(horizontal = 24.dp),
            contentAlignment = Alignment.Center,
        ) { Text(stringResource(R.string.hsk_course_nav_training), color = PompColors.OnCinnabar, fontSize = 16.sp, fontWeight = FontWeight.Bold) }
    }
}
