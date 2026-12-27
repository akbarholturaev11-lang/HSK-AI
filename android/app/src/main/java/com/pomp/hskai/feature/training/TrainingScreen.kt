package com.pomp.hskai.feature.training

import androidx.annotation.StringRes
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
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
 * Every size follows the phone, so the six cards fit without scrolling from
 * 320×568 up; larger letters may make the page scroll instead of cutting them.
 * The tools, their limits and their results are the ones Practice and AI Voice have.
 */
@Composable
fun TrainingHub(training: Training, onOpen: (PracticeSection) -> Unit, modifier: Modifier = Modifier) {
    val covered = LocalMainBottomInset.current
    BoxWithConstraints(modifier.fillMaxSize().testTag("training-hub")) {
        val across = maxWidth
        val free = maxHeight - covered
        val wide = across >= 640.dp && across > maxHeight
        val k = minOf(across.value / 390f, free.value / PAGE).coerceIn(0.66f, 1.12f)
        fun dp(value: Int, atLeast: Int = 0): Dp = maxOf(value * k, atLeast.toFloat()).dp
        fun sp(value: Int, atLeast: Int = 0): TextUnit = maxOf(value * k, atLeast.toFloat()).sp
        val gap = dp(12)
        val voice: @Composable (Modifier) -> Unit = { VoiceCard(it, ::dp, ::sp, wide) { onOpen(PracticeSection.VOICE) } }
        val pair: @Composable (Modifier) -> Unit = { shape ->
            Row(shape, horizontalArrangement = Arrangement.spacedBy(gap)) {
                BigCard(TrainingSign.DICTIONARY, R.string.hsk_course_training_dict, listOf(Color(0xFF17734A), Color(0xFF3CBD80)), Color.White,
                    Modifier.weight(1f).fillMaxHeight(), ::dp, ::sp) { onOpen(PracticeSection.DICTIONARY) }
                BigCard(TrainingSign.TEST, R.string.hsk_course_training_test, listOf(Color(0xFFFFB02E), Color(0xFFFFD66B)), Color(0xFF3A2C08),
                    Modifier.weight(1f).fillMaxHeight(), ::dp, ::sp) { onOpen(PracticeSection.TESTS) }
            }
        }
        val dark = PompColors.IsDark
        val rows = listOf(
            RowSpec(TrainingSign.RECOGNITION, R.string.hsk_course_recog, if (dark) PompColors.BlueSoft else Color(0xFFDDECF8), waiting(training.recognition, words = true)) { onOpen(PracticeSection.RECOGNITION) },
            RowSpec(TrainingSign.PRONUNCIATION, R.string.hsk_course_training_pron, if (dark) PompColors.GoldSoft else Color(0xFFFFE9C9), waiting(training.pronunciation, words = true)) { onOpen(PracticeSection.PRONUNCIATION) },
            RowSpec(TrainingSign.MISTAKES, R.string.hsk_course_mistakes, if (dark) PompColors.FlameSoft else Color(0xFFFBDDD7), waiting(training.mistakes, words = false)) { onOpen(PracticeSection.MISTAKES) },
        )
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState())
                .padding(start = 16.dp, end = 16.dp, top = dp(14), bottom = dp(12) + covered),
        ) {
            HskSectionTitle(stringResource(R.string.hsk_course_nav_training), Modifier.padding(bottom = dp(12)))
            if (wide) {
                Row(Modifier.fillMaxWidth().height(maxOf(300.dp, free - dp(80))), horizontalArrangement = Arrangement.spacedBy(gap)) {
                    voice(Modifier.weight(1.2f).fillMaxHeight())
                    Column(Modifier.weight(2f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(gap)) {
                        pair(Modifier.fillMaxWidth().weight(1.15f))
                        rows.forEach { ToolRow(it, Modifier.fillMaxWidth().weight(0.4f), ::dp, ::sp) }
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(gap)) {
                    voice(Modifier.fillMaxWidth().heightIn(min = dp(176, 118)))
                    pair(Modifier.fillMaxWidth().height(dp(146, 90)))
                    Column(verticalArrangement = Arrangement.spacedBy(dp(10))) {
                        rows.forEach { ToolRow(it, Modifier.fillMaxWidth().heightIn(min = dp(76, 48)), ::dp, ::sp) }
                    }
                }
            }
        }
    }
}

/** The height of the page at its design size: the title, the six cards and the space between them. */
private const val PAGE = 668f

@Composable
private fun VoiceCard(modifier: Modifier, dp: (Int, Int) -> Dp, sp: (Int, Int) -> TextUnit, wide: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(dp(26, 0))
    Box(modifier.clip(shape).background(Color(0xFF0C0807)).clickable(role = Role.Button, onClick = onClick).testTag("training-voice")) {
        if (wide) {
            VoiceV8HomeOrb(Modifier.align(Alignment.Center).widthIn(max = 260.dp).fillMaxHeight(0.46f).aspectRatio(1f, matchHeightConstraintsFirst = true))
        } else {
            VoiceV8HomeOrb(Modifier.align(Alignment.CenterEnd).padding(end = dp(12, 0)).size(dp(140, 96)))
        }
        Column(Modifier.padding(dp(20, 0)).then(if (wide) Modifier.fillMaxHeight() else Modifier.heightIn(min = dp(136, 78))),
            verticalArrangement = Arrangement.SpaceBetween) {
            Text(
                stringResource(R.string.hsk_course_training_voice), color = Color.White, fontSize = sp(27, 0), lineHeight = sp(31, 0),
                fontWeight = FontWeight.Bold, letterSpacing = (-0.4).sp, modifier = Modifier.fillMaxWidth(if (wide) 1f else 0.6f),
            )
            Row(
                Modifier.padding(top = 6.dp).background(Color(0xFFE04A40), RoundedCornerShape(24.dp)).heightIn(min = dp(48, 38)).padding(horizontal = dp(18, 0)),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Icon(Icons.Filled.Phone, null, tint = Color.White, modifier = Modifier.size(20.dp))
                Text(stringResource(R.string.hsk_course_training_talk), color = Color.White, fontSize = sp(16, 14), fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
private fun BigCard(sign: TrainingSign, @StringRes name: Int, colors: List<Color>, ink: Color, modifier: Modifier, dp: (Int, Int) -> Dp,
    sp: (Int, Int) -> TextUnit, onClick: () -> Unit) {
    Box(modifier.clip(RoundedCornerShape(dp(26, 0))).background(Brush.linearGradient(colors)).clickable(role = Role.Button, onClick = onClick)
        .testTag("training-${sign.name.lowercase()}")) {
        TrainingArt(sign, Modifier.align(Alignment.BottomEnd).padding(end = 6.dp).offset(y = 5.dp).fillMaxHeight(0.74f).aspectRatio(1.1f, matchHeightConstraintsFirst = true))
        Text(stringResource(name), color = ink, fontSize = sp(21, 0), lineHeight = sp(24, 0), fontWeight = FontWeight.Bold,
            modifier = Modifier.padding(horizontal = dp(16, 0), vertical = dp(15, 0)))
    }
}

private class RowSpec(val sign: TrainingSign, @StringRes val name: Int, val back: Color, val waits: String?, val onClick: () -> Unit)

@Composable
private fun ToolRow(row: RowSpec, modifier: Modifier, dp: (Int, Int) -> Dp, sp: (Int, Int) -> TextUnit) {
    Row(
        modifier.clip(RoundedCornerShape(dp(24, 0))).background(row.back).clickable(role = Role.Button, onClick = row.onClick)
            .padding(start = dp(14, 0), end = dp(18, 0), top = dp(4, 0), bottom = dp(4, 0)).semantics(mergeDescendants = true) {}
            .testTag("training-${row.sign.name.lowercase()}"),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        TrainingArt(row.sign, Modifier.height(dp(64, 42)).aspectRatio(1.1f))
        Text(stringResource(row.name), color = PompColors.Ink, fontSize = sp(18, 15), lineHeight = sp(21, 18), fontWeight = FontWeight.Bold,
            modifier = Modifier.weight(1f).padding(horizontal = dp(14, 0)))
        if (row.waits != null) Text(row.waits, color = PompColors.InkSecondary, fontSize = sp(15, 13), fontWeight = FontWeight.SemiBold, maxLines = 1)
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
