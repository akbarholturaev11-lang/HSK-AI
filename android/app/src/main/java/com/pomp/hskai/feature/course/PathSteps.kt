package com.pomp.hskai.feature.course

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.wrapContentWidth
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Phone
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompColors
import com.pomp.hskai.core.design.components.HskNewLabel
import com.pomp.hskai.domain.model.PathStep
import com.pomp.hskai.domain.model.PathStepKind
import com.pomp.hskai.domain.model.PathStepState
import com.pomp.hskai.feature.practice.DrillMode

/**
 * A step between two lessons: an exercise, a video of Lenta or an AI call.
 *
 * Smaller than a lesson and square, in the colour of its tool, so a lesson
 * stays the main thing on the path. The server says where a step stands and
 * whether it is done (`course_path_steps.py`); the Mini App and the PWA draw
 * the same ones in `course-v3.html`.
 */
@Composable
internal fun PathStepNode(step: PathStep, new: Boolean, onClick: () -> Unit) {
    val name = pathStepName(step.kind)
    val ahead = step.state == PathStepState.NEXT
    val look = if (ahead) StepLook(PompColors.Divider, PompColors.InkDisabled, PompColors.LockedDepth) else stepLook(step.kind)
    Box(
        Modifier.size(76.dp).clickable(enabled = !ahead, role = Role.Button, onClick = onClick)
            .semantics { contentDescription = name }.testTag("path-step-${step.after}-${step.kind.name.lowercase()}"),
        contentAlignment = Alignment.Center,
    ) {
        Box(Modifier.size(56.dp).offset(y = 4.dp).background(look.depth, StepShape))
        Box(Modifier.size(56.dp).background(look.back, StepShape), contentAlignment = Alignment.Center) {
            when (step.kind) {
                PathStepKind.RECOGNITION -> Text("火", color = look.ink, fontSize = stepGlyph(), lineHeight = stepGlyph(), fontWeight = FontWeight.Bold)
                PathStepKind.PRONUNCIATION -> MiniAppNodeIcon(CourseNodeIconKind.Microphone, tint = look.ink, size = 26.dp)
                PathStepKind.MISTAKES -> StepIcon(Icons.Filled.Refresh, look.ink)
                PathStepKind.STORY -> StepIcon(Icons.Filled.PlayArrow, look.ink)
                PathStepKind.VOICE -> StepIcon(Icons.Filled.Phone, look.ink)
            }
        }
        if (step.state == PathStepState.DONE) {
            Box(
                Modifier.align(Alignment.TopEnd).offset(x = (-4).dp, y = 4.dp).size(22.dp)
                    .background(PompColors.Jade, CircleShape).border(2.dp, PompColors.Paper, CircleShape),
                contentAlignment = Alignment.Center,
            ) { MiniAppNodeIcon(CourseNodeIconKind.Check, tint = PompColors.Paper, size = 12.dp) }
        }
        if (new) HskNewLabel("path-steps", Modifier.align(Alignment.CenterStart).offset(x = 66.dp).wrapContentWidth(Alignment.Start, unbounded = true))
    }
}

/** The short names of the day's plan, so that a step and a task are called the same. */
@Composable
internal fun pathStepName(kind: PathStepKind): String = stringResource(
    when (kind) {
        PathStepKind.RECOGNITION -> R.string.today_task_chars
        PathStepKind.PRONUNCIATION -> R.string.today_task_pron
        PathStepKind.MISTAKES -> R.string.today_task_mistakes
        PathStepKind.STORY -> R.string.hsk_course_nav_stories
        PathStepKind.VOICE -> R.string.today_task_talk
    },
)

/** The exercise that opens over the course; a step without one has a screen of its own. */
internal val PathStepKind.drill: DrillMode?
    get() = when (this) {
        PathStepKind.RECOGNITION -> DrillMode.RECOGNITION
        PathStepKind.PRONUNCIATION -> DrillMode.PRONUNCIATION
        PathStepKind.MISTAKES, PathStepKind.STORY, PathStepKind.VOICE -> null
    }

private val StepShape = RoundedCornerShape(18.dp)

private class StepLook(val back: Color, val ink: Color, val depth: Color)

/** The colours of the web's `.node.step`. */
@Composable
private fun stepLook(kind: PathStepKind): StepLook = if (PompColors.IsDark) when (kind) {
    PathStepKind.RECOGNITION -> StepLook(PompColors.BlueSoft, Color(0xFF9ADCF5), Color(0xFF083A50))
    PathStepKind.PRONUNCIATION -> StepLook(PompColors.GoldSoft, PompColors.GoldInk, Color(0xFF083A50))
    PathStepKind.MISTAKES -> StepLook(PompColors.FlameSoft, PompColors.FlameInk, Color(0xFF083A50))
    PathStepKind.STORY, PathStepKind.VOICE -> StepLook(Color(0xFFF5FAFD), Color(0xFF002F49), Color(0xFFB8CDDA))
} else when (kind) {
    PathStepKind.RECOGNITION -> StepLook(Color(0xFFDDECF8), Color(0xFF2C6C9E), Color(0xFFB9D3E8))
    PathStepKind.PRONUNCIATION -> StepLook(Color(0xFFFFE9C9), Color(0xFFA86A10), Color(0xFFECD0A3))
    PathStepKind.MISTAKES -> StepLook(Color(0xFFFBDDD7), Color(0xFFB23A30), Color(0xFFECBDB4))
    PathStepKind.STORY, PathStepKind.VOICE -> StepLook(Color(0xFF241814), Color.White, Color(0xFF0D0806))
}

@Composable
private fun StepIcon(icon: ImageVector, ink: Color) = Icon(icon, contentDescription = null, tint = ink, modifier = Modifier.size(28.dp))

/** The character is a picture here: larger letters must not push it out of its square. */
@Composable
private fun stepGlyph() = with(androidx.compose.ui.platform.LocalDensity.current) { 26.dp.toSp() }
