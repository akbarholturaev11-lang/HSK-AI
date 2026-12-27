package com.pomp.hskai.feature.moments

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDownward
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineBreak
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pomp.hskai.R
import com.pomp.hskai.core.design.components.HskMoment
import com.pomp.hskai.core.design.components.HskPrimaryButton
import com.pomp.hskai.core.design.components.PandaCompanion
import com.pomp.hskai.core.design.components.PandaScene
import com.pomp.hskai.core.design.components.rememberHskCues
import com.pomp.hskai.feature.course.CourseChoiceSheet
import kotlinx.coroutines.launch

/**
 * The two questions of the course home (openspec/changes/early-days-retention):
 * bottom sheets with the hybrid hero, as on the web hosts. The system's back, a
 * swipe down and a tap outside are «Later».
 */
@Composable
internal fun EarlyDaysHome(
    asked: EarlyDays,
    currentLevel: String,
    environment: StreakMomentEnvironment?,
    onClosed: () -> Unit,
    onContinue: (LeftLesson) -> Unit,
    onStarter: () -> Unit,
    onLevel: (LevelAnswer) -> Unit,
    onPromise: suspend (YearGoal, Int) -> Boolean,
) {
    LaunchedEffect(asked.key) {
        MomentLedger.mark(asked.key)
        environment?.fire(asked.key, "shown")
    }
    val later = {
        environment?.fire(asked.key, "close")
        onClosed()
    }
    when (asked) {
        is LeftLesson -> {
            var levels by remember(asked.key) { mutableStateOf(false) }
            if (levels) {
                CourseChoiceSheet(
                    hsk30 = null, currentLevel = currentLevel, only = asked.harder, onDismiss = later,
                    onConfirm = { _, level ->
                        onClosed()
                        if (level != null) onLevel(LevelAnswer(level, asked.key, "harder"))
                    },
                )
            } else EarlyDaysSheet(onDismiss = later) {
                LeftLessonContent(
                    asked = asked,
                    onContinue = {
                        environment?.fire(asked.key, "done")
                        onClosed()
                        onContinue(asked)
                    },
                    onEasier = { start ->
                        onClosed()
                        when (start) {
                            is EasierStart.Level -> onLevel(LevelAnswer(start.level, asked.key, "easier"))
                            EasierStart.Starter -> {
                                environment?.fire(asked.key, "easier")
                                onStarter()
                            }
                        }
                    },
                    onHarder = { levels = true },
                )
            }
        }
        is YearGoal -> {
            var promised by remember(asked.key) { mutableStateOf<Int?>(null) }
            var saving by remember(asked.key) { mutableStateOf(false) }
            var failed by remember(asked.key) { mutableStateOf(false) }
            val scope = rememberCoroutineScope()
            val context = LocalContext.current
            EarlyDaysSheet(onDismiss = { if (promised == null && !saving) later() else onClosed() }) {
                val minutes = promised
                if (minutes == null) YearGoalContent(
                    asked = asked, saving = saving, failed = failed, onLater = later,
                    onPromise = { chosen ->
                        saving = true
                        failed = false
                        scope.launch {
                            if (onPromise(asked, chosen)) promised = chosen else failed = true
                            saving = false
                        }
                    },
                    onChoice = { failed = false },
                ) else YearPromiseContent(
                    year = asked.year, minutes = minutes, onDone = onClosed,
                    onShare = { words ->
                        environment?.fire(asked.key, "share")
                        shareMoment(context, words, StreakMoments.shareUrl(environment?.botUsername))
                    },
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun EarlyDaysSheet(onDismiss: () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    ModalBottomSheet(
        onDismissRequest = onDismiss, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = Color.White, dragHandle = null, shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp),
        content = content,
    )
}

/** The hero of a question: the sky, the Panda on its pedestal and the words above it. */
@Composable
private fun AskHero(pal: StoryPal, scene: PandaScene, cue: String, words: String?) {
    val motion = remember { motionEnabled() }
    val short = shortScreen()
    // With a large font the words may take two lines, and the Panda stays below them.
    val lines = if (words == null) 0f else ((LocalDensity.current.fontScale - 1f) * 100f).coerceIn(0f, 66f)
    Box(Modifier.fillMaxWidth().height((if (short) 226 else 290).dp + lines.dp)) {
        StoryHero(
            pal = pal, scene = null, cue = cue, motionOff = !motion, toWhite = true, pandaBottom = 0.dp,
            modifier = Modifier.fillMaxSize(),
            stage = {
                PandaCompanion(
                    scene = scene, cue = cue, allowMotion = motion, startDelayMillis = 500,
                    modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = if (short) 30.dp else 38.dp)
                        .size(if (short) 118.dp else 160.dp, if (short) 130.dp else 176.dp),
                )
            },
        )
        if (words != null) JourneyBubble(
            words, Modifier.align(Alignment.TopCenter).padding(top = if (short) 12.dp else 20.dp, start = 24.dp, end = 24.dp), title = true,
        )
    }
}

@Composable
internal fun LeftLessonContent(
    asked: LeftLesson,
    onContinue: () -> Unit,
    onEasier: (EasierStart) -> Unit,
    onHarder: () -> Unit,
) {
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).navigationBarsPadding().padding(bottom = 16.dp).testTag("first-lesson"),
    ) {
        AskHero(StoryLook.JADE, PandaScene.Guide, "first-lesson", stringResource(R.string.hsk_course_first_return_title))
        Column(
            Modifier.padding(start = 20.dp, end = 20.dp, top = if (shortScreen()) 12.dp else 14.dp),
            verticalArrangement = Arrangement.spacedBy(if (shortScreen()) 8.dp else 10.dp),
        ) {
            AskRow(Icons.Filled.PlayArrow, StoryLook.JADE, stringResource(R.string.hsk_course_first_return_go), null, "done", onContinue)
            asked.easier?.let { start ->
                AskRow(
                    Icons.Filled.ArrowDownward, StoryLook.BLUE, stringResource(R.string.hsk_course_first_return_easier),
                    when (start) {
                        is EasierStart.Level -> "HSK " + start.level.filter(Char::isDigit)
                        EasierStart.Starter -> stringResource(R.string.hsk_course_foundation_zero_title)
                    },
                    "easier",
                ) { onEasier(start) }
            }
            if (asked.harder.isNotEmpty()) {
                AskRow(Icons.Filled.ArrowUpward, StoryLook.VIOLET, stringResource(R.string.hsk_course_first_return_harder), null, "harder", onHarder)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AskRow(icon: ImageVector, look: StoryPal, label: String, place: String?, tag: String, onClick: () -> Unit) {
    val shape = RoundedCornerShape(18.dp)
    Row(
        Modifier.fillMaxWidth().clip(shape).background(HybridLooks.Stroke).clickable(role = Role.Button, onClick = onClick)
            .padding(start = 2.dp, top = 2.dp, end = 2.dp, bottom = 4.dp).background(Color.White, RoundedCornerShape(16.dp))
            .heightIn(min = if (shortScreen()) 50.dp else 56.dp).padding(start = 8.dp, end = 14.dp, top = 6.dp, bottom = 6.dp)
            .testTag("first-lesson-$tag"),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Box(Modifier.size(42.dp).background(look.soft, RoundedCornerShape(13.dp)), contentAlignment = Alignment.Center) {
            Icon(icon, contentDescription = null, tint = look.ink, modifier = Modifier.size(24.dp))
        }
        // The place stands at the end of the line; with a long language or a large font, under the words.
        FlowRow(Modifier.weight(1f), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(
                label, color = HybridLooks.Ink, fontSize = 17.sp, lineHeight = 21.sp, fontWeight = FontWeight.ExtraBold,
                modifier = Modifier.align(Alignment.CenterVertically).padding(end = 10.dp),
            )
            if (place != null) Text(
                place, color = HybridLooks.InkSoft, fontSize = 14.sp, lineHeight = 18.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.align(Alignment.CenterVertically),
            )
        }
    }
}

@Composable
internal fun YearGoalContent(
    asked: YearGoal,
    saving: Boolean,
    failed: Boolean,
    onPromise: (Int) -> Unit,
    onLater: () -> Unit,
    onChoice: () -> Unit = {},
) {
    var chosen by remember(asked.key) { mutableStateOf(asked.current) }
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).navigationBarsPadding().padding(bottom = 8.dp).testTag("year-goal"),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        AskHero(StoryLook.FLAME, PandaScene.Cheer, "year-goal", stringResource(R.string.hsk_course_year_goal_title).replace("{year}", asked.year))
        Row(
            Modifier.fillMaxWidth().padding(start = 14.dp, end = 14.dp, top = 16.dp).selectableGroup(),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            val unit = stringResource(R.string.hsk_course_year_goal_minutes)
            asked.choices.forEach { minutes ->
                MinutesChoice(
                    minutes, unit, selected = minutes == chosen, enabled = !saving, modifier = Modifier.weight(1f),
                ) {
                    chosen = minutes
                    onChoice()
                }
            }
        }
        Text(
            if (failed) stringResource(R.string.moments_error) else "",
            color = Color(0xFFC0392B), fontSize = 14.sp, lineHeight = 20.sp, textAlign = TextAlign.Center,
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 6.dp).semantics { liveRegion = LiveRegionMode.Polite }.testTag("year-goal-error"),
        )
        HskPrimaryButton(
            text = stringResource(R.string.hsk_course_year_goal_promise).uppercase(), onClick = { chosen?.let(onPromise) },
            enabled = chosen != null && !saving, loading = saving,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp).testTag("year-goal-promise"),
        )
        QuietButton(stringResource(R.string.moments_later), "year-goal-later", enabled = !saving, onClick = onLater)
    }
}

@Composable
private fun MinutesChoice(minutes: Int, unit: String, selected: Boolean, enabled: Boolean, modifier: Modifier, onClick: () -> Unit) {
    val look = StoryLook.FLAME
    val shape = RoundedCornerShape(16.dp)
    // Five choices share the width of the phone, so a large font grows them only as far as they fit.
    val scale = LocalDensity.current.fontScale
    fun fit(size: Int, most: Float) = (size * minOf(1f, most / scale)).sp
    Column(
        modifier.heightIn(min = 66.dp).clip(shape).background(if (selected) look.soft else Color.White)
            .border(2.dp, if (selected) look.top else HybridLooks.Stroke, shape)
            .selectable(selected = selected, enabled = enabled, role = Role.RadioButton, onClick = onClick)
            .padding(vertical = 9.dp).testTag("year-goal-$minutes"),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
    ) {
        Text(
            "$minutes", color = if (selected) look.ink else HybridLooks.Ink, fontSize = fit(24, 1.3f), lineHeight = fit(28, 1.3f), fontWeight = FontWeight.Black,
        )
        Text(
            unit.replace("{n}", "").trim(), color = if (selected) look.ink else HybridLooks.InkSoft,
            fontSize = fit(11, 1.1f), lineHeight = fit(15, 1.1f), fontWeight = FontWeight.Bold, maxLines = 1,
        )
    }
}

/** The promise as a card; it goes to others only by the learner's own tap, as plain words. */
@Composable
internal fun YearPromiseContent(year: String, minutes: Int, onDone: () -> Unit, onShare: (String) -> Unit) {
    val words = stringResource(R.string.hsk_course_year_goal_card).replace("{year}", year).replace("{n}", "$minutes")
    val look = StoryLook.GOLD
    val cues = rememberHskCues()
    LaunchedEffect(Unit) { cues.play(HskMoment.SET) }
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).navigationBarsPadding().padding(bottom = 8.dp).testTag("year-promise"),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        AskHero(look, PandaScene.Cheer, "year-promise", null)
        Text(
            words,
            style = TextStyle(
                color = look.ink, fontSize = 24.sp, lineHeight = 30.sp, fontWeight = FontWeight.Black,
                textAlign = TextAlign.Center, lineBreak = LineBreak.Heading,
            ),
            modifier = Modifier.padding(horizontal = 20.dp).offset(y = (-20).dp).fillMaxWidth()
                .background(Color.White, RoundedCornerShape(22.dp)).border(2.dp, look.ped, RoundedCornerShape(22.dp))
                .padding(horizontal = 18.dp, vertical = 20.dp).semantics { heading() }.testTag("year-promise-card"),
        )
        HskPrimaryButton(
            text = stringResource(R.string.hsk_course_year_goal_next).uppercase(), onClick = onDone,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp).testTag("year-promise-next"),
        )
        QuietButton(stringResource(R.string.moments_share), "year-promise-share", onClick = { onShare(words) })
    }
}

@Composable
private fun QuietButton(text: String, tag: String, enabled: Boolean = true, onClick: () -> Unit) {
    TextButton(onClick = onClick, enabled = enabled, modifier = Modifier.padding(top = 4.dp).testTag(tag)) {
        Text(text, color = HybridLooks.InkSoft, fontSize = 16.sp, fontWeight = FontWeight.Bold)
    }
}
