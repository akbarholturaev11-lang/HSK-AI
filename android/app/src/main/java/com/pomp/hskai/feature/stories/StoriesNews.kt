package com.pomp.hskai.feature.stories

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineBreak
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import coil.compose.AsyncImage
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompColors
import com.pomp.hskai.core.network.MediaUrl
import com.pomp.hskai.data.api.AndroidHintDto
import com.pomp.hskai.domain.model.Training

/** The key under which the server sends the window and remembers that it was seen. */
const val STORIES_NEWS = "hint_new_stories"

/** The window that shows Lenta as a new section: the server has one for this learner, Lenta has a film and was not [found] without it. */
fun List<AndroidHintDto>.storiesNews(training: Training?, found: Boolean = false): AndroidHintDto? =
    firstOrNull { it.key == STORIES_NEWS && !found && (training?.stories ?: 0) > 0 }

/** Lenta as a new section, in the middle of the course home: a film's picture, what it is, and one button into it. */
@Composable
fun StoriesNewsDialog(news: AndroidHintDto, onTry: () -> Unit, onDismiss: () -> Unit) {
    // A dialog has its own context; the app's language is read outside it.
    val close = stringResource(R.string.hsk_common_action_close)
    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        BoxWithConstraints(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            val picture = minOf(230.dp, maxHeight * 0.34f)
            val name = if (maxWidth < 360.dp) 20.sp else 24.sp // one line on the smallest phone too
            Surface(
                modifier = Modifier.padding(horizontal = 20.dp).widthIn(max = 380.dp).fillMaxWidth()
                    .heightIn(max = maxHeight * 0.92f).testTag("stories-news"),
                shape = RoundedCornerShape(26.dp),
                color = PompColors.PaperRaised,
                shadowElevation = 18.dp,
            ) {
                Column(Modifier.verticalScroll(rememberScrollState()), horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(
                        Modifier.fillMaxWidth().height(picture)
                            .background(Brush.linearGradient(listOf(Color(0xFFFFB02E), Color(0xFFE04A40)))),
                        contentAlignment = Alignment.Center,
                    ) {
                        AsyncImage(model = MediaUrl.story(news.image), contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                        Icon(Icons.Filled.PlayArrow, null, tint = Color.White, modifier = Modifier.size(80.dp))
                        IconButton(
                            onClick = onDismiss,
                            modifier = Modifier.align(Alignment.TopEnd).padding(8.dp).size(48.dp).background(Color(0xB81B0F0C), CircleShape),
                        ) { Icon(Icons.Filled.Close, close, tint = Color.White) }
                    }
                    Column(Modifier.padding(horizontal = 22.dp, vertical = 20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(
                            news.title, color = PompColors.Ink, fontSize = name, lineHeight = 29.sp, fontWeight = FontWeight.Bold,
                            textAlign = TextAlign.Center, modifier = Modifier.semantics { heading() },
                        )
                        Spacer(Modifier.height(8.dp))
                        Text(
                            news.body, color = PompColors.InkSecondary, fontSize = 15.sp, lineHeight = 22.sp, textAlign = TextAlign.Center,
                            style = LocalTextStyle.current.copy(lineBreak = LineBreak.Heading), // two even lines
                        )
                        Spacer(Modifier.height(20.dp))
                        Button(
                            onClick = onTry,
                            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
                            shape = RoundedCornerShape(14.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = PompColors.Cinnabar, contentColor = PompColors.OnCinnabar),
                        ) { Text(news.action, fontSize = 16.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center) }
                    }
                }
            }
        }
    }
}
