package com.pomp.hskai.feature.ad

import android.view.LayoutInflater
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.VolumeOff
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.window.DialogWindowProvider
import androidx.core.view.WindowCompat
import androidx.media3.common.Player
import androidx.media3.ui.AspectRatioFrameLayout
import androidx.media3.ui.PlayerView
import com.pomp.hskai.R
import com.pomp.hskai.core.design.components.FullScreenDialogInsets

/** The whole window over everything else, for an ad and for the video that gives a lesson back. */
@Composable
internal fun FilmWindow(onBack: () -> Unit, darkBack: Boolean = true, content: @Composable () -> Unit) {
    val context = LocalContext.current
    val configuration = LocalConfiguration.current
    val density = LocalDensity.current
    Dialog(onDismissRequest = onBack, properties = DialogProperties(usePlatformDefaultWidth = false,
        decorFitsSystemWindows = false, dismissOnClickOutside = false)) {
        CompositionLocalProvider(LocalContext provides context, LocalConfiguration provides configuration,
            LocalDensity provides density) {
            FullScreenDialogInsets()
            val view = LocalView.current
            DisposableEffect(view, darkBack) {
                (view.parent as? DialogWindowProvider)?.window?.let { window ->
                    WindowCompat.getInsetsController(window, view).run {
                        isAppearanceLightStatusBars = !darkBack
                        isAppearanceLightNavigationBars = !darkBack
                    }
                }
                onDispose { }
            }
            // The window takes the whole screen a moment after it opens; until then
            // its content would stand under the clock and then jump down.
            val insets = WindowInsets.safeDrawing
            var settled by remember { mutableStateOf(false) }
            LaunchedEffect(Unit) {
                var frames = 0
                while (insets.getTop(density) == 0 && frames++ < SETTLE_FRAMES) withFrameNanos { }
                settled = true
            }
            if (settled) content()
        }
    }
}

private const val SETTLE_FRAMES = 20

/**
 * The film, whole: nothing is cropped (owner, 2026-12-28). It is prepared here and not with its player:
 * a decoder that starts before there is a place to draw keeps the picture black on some devices.
 */
@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
@Composable
internal fun FilmPicture(player: Player) = AndroidView(modifier = Modifier.fillMaxSize(), factory = {
    (LayoutInflater.from(it).inflate(R.layout.story_film, null) as PlayerView).apply {
        resizeMode = AspectRatioFrameLayout.RESIZE_MODE_FIT
        setPlayer(player)
        player.prepare()
    }
})

/**
 * On the picture: a ring that fills and then becomes the cross, the sound, the link.
 * [muted] is null for a still picture, which has no sound; [linkText] is null without a link.
 */
@Composable
internal fun FilmScreen(
    part: Float,
    seconds: Int,
    playing: Boolean,
    closable: Boolean,
    muted: Boolean?,
    linkText: String?,
    onToggle: () -> Unit,
    onSound: () -> Unit,
    onLink: () -> Unit,
    onClose: () -> Unit,
    picture: @Composable BoxScope.() -> Unit,
) {
    val round = Modifier.size(48.dp).background(Color.Black.copy(alpha = .45f), CircleShape)
    Box(Modifier.fillMaxSize().background(Color.Black).testTag("restore-video")) {
        picture()
        if (muted != null) Box(Modifier.fillMaxSize().clickable(remember { MutableInteractionSource() }, null, onClick = onToggle),
            contentAlignment = Alignment.Center) {
            if (!playing) Icon(Icons.Default.PlayArrow, stringResource(R.string.hsk_course_pro_offer_watch_play),
                tint = Color.White, modifier = Modifier.size(76.dp).background(Color.Black.copy(alpha = .6f), CircleShape)
                    .padding(14.dp).testTag("restore-play"))
        }
        Row(Modifier.align(Alignment.TopCenter).safeDrawingPadding().padding(horizontal = 14.dp, vertical = 8.dp).fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween) {
            val left = kotlin.math.ceil(seconds * (1f - part)).toInt()
            val label = if (closable) stringResource(R.string.hsk_course_pro_offer_watch_close)
                else stringResource(R.string.hsk_course_pro_offer_watch_left).replace("{n}", left.toString())
            IconButton(onClick = onClose, enabled = closable, modifier = round.semantics { contentDescription = label }
                .testTag("restore-ring")) {
                Canvas(Modifier.size(40.dp)) {
                    val line = 3.4.dp.toPx()
                    val box = Size(size.width - line, size.height - line)
                    drawArc(Color.White.copy(alpha = .35f), 0f, 360f, false, Offset(line / 2, line / 2), box, style = Stroke(line))
                    drawArc(Color.White, -90f, 360f * part, false, Offset(line / 2, line / 2), box,
                        style = Stroke(line, cap = StrokeCap.Round))
                }
                if (closable) Icon(Icons.Default.Close, null, tint = Color.White, modifier = Modifier.size(22.dp))
            }
            if (muted != null) IconButton(onClick = onSound, modifier = round.testTag("restore-sound")) {
                Icon(if (muted) Icons.AutoMirrored.Filled.VolumeOff else Icons.AutoMirrored.Filled.VolumeUp,
                    stringResource(if (muted) R.string.hsk_course_beginner_intro_voice_off
                        else R.string.hsk_course_beginner_intro_voice_on), tint = Color.White)
            }
        }
        if (linkText != null) Button(onClick = onLink, shape = RoundedCornerShape(16.dp),
            modifier = Modifier.align(Alignment.BottomCenter).safeDrawingPadding().padding(16.dp).widthIn(max = 480.dp)
                .fillMaxWidth().heightIn(min = 50.dp).testTag("restore-link"),
            colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Color(0xFF1D1A16))) {
            Text(linkText, fontSize = 16.sp, fontWeight = FontWeight.ExtraBold, textAlign = TextAlign.Center)
        }
    }
}
