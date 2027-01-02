package com.pomp.hskai.feature.stories

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.gestures.rememberDraggableState
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.ime
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.StarBorder
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.collapse
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.expand
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.paneTitle
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pomp.hskai.R
import com.pomp.hskai.core.design.PompColors
import com.pomp.hskai.data.api.StoryPartDto
import kotlin.math.roundToInt

/**
 * The three sheets of Lenta. A question lifts its sheet, and a strip of the
 * picture always stays above it; a tap there closes the sheet.
 */
@Composable
internal fun BoxScope.StorySheets(
    state: StoriesUiState,
    scale: StoryScale,
    actions: StoriesActions,
    screen: Dp,
    gap: Dp,
    /** How much of the screen a sheet may take before a question is asked. */
    share: Float,
    modifier: Modifier,
) {
    val open = state.sheet
    AnimatedVisibility(open != null, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
        Box(Modifier.fillMaxSize().background(Color(0x77000000)).pointerInput(Unit) { detectTapGestures { actions.closeSheet() } })
    }
    // The closing sheet keeps what it showed.
    var last by remember { mutableStateOf<StorySheet?>(null) }
    if (open != null) last = open
    val keyboard = WindowInsets.ime.asPaddingValues().calculateBottomPadding()
    val bottom = if (keyboard > 0.dp) 0.dp else WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    AnimatedVisibility(
        open != null,
        enter = slideInVertically(tween(240)) { it },
        exit = slideOutVertically(tween(240)) { it },
        modifier = modifier.padding(bottom = keyboard),
    ) {
        val sheet = last ?: return@AnimatedVisibility
        var typing by remember { mutableStateOf(false) }
        val tall = sheet.talk?.said?.isNotEmpty() == true || typing
        var drag by remember { mutableFloatStateOf(0f) }
        val far = with(LocalDensity.current) { 80.dp.toPx() }
        val title = when (sheet) {
            is StorySheet.Word -> sheet.word
            is StorySheet.Line -> stringResource(R.string.hsk_course_stories_ask)
            StorySheet.Settings -> stringResource(R.string.hsk_course_voice_page_settings)
        }
        Column(
            Modifier
                .offset { IntOffset(0, drag.roundToInt()) }
                .fillMaxWidth()
                .clip(RoundedCornerShape(topStart = 26.dp, topEnd = 26.dp))
                .background(PompColors.CardSurface)
                .pointerInput(Unit) { detectTapGestures {} }
                .animateContentSize(tween(280))
                .then(if (tall) Modifier.height((screen - gap - keyboard).coerceAtLeast(200.dp)) else Modifier.heightIn(max = (screen * share - keyboard).coerceAtLeast(200.dp)))
                .semantics { paneTitle = title }
                .testTag("stories-sheet"),
        ) {
            val hold = Modifier.draggable(
                rememberDraggableState { drag = (drag + it).coerceAtLeast(0f) },
                Orientation.Vertical,
                onDragStopped = { if (drag > far) actions.closeSheet(); drag = 0f },
            )
            Box(hold.fillMaxWidth().height(20.dp), contentAlignment = Alignment.Center) {
                Box(Modifier.size(40.dp, 4.dp).background(PompColors.Divider, CircleShape))
            }
            when (sheet) {
                is StorySheet.Word -> state.part?.let { WordSheet(it, sheet, state, scale, actions, tall, hold, bottom) { on -> typing = on } }
                is StorySheet.Line -> state.part?.let { LineSheet(it, sheet, scale, actions, tall, hold, bottom) { on -> typing = on } }
                StorySheet.Settings -> SettingsSheet(state, scale, actions, hold, bottom)
            }
        }
    }
}

@Composable
private fun ColumnScope.WordSheet(
    part: StoryPartDto,
    sheet: StorySheet.Word,
    state: StoriesUiState,
    scale: StoryScale,
    actions: StoriesActions,
    tall: Boolean,
    hold: Modifier,
    bottom: Dp,
    onTyping: (Boolean) -> Unit,
) {
    val row = part.words[sheet.word] ?: return
    val mark = state.mark(sheet.word)
    val kept = sheet.word in state.saved
    Row(hold.fillMaxWidth().padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(sheet.word, style = HanziStyle, fontSize = scale.sp(if (tall) 36 else 50), lineHeight = scale.sp(if (tall) 40 else 55), color = PompColors.Ink,
            modifier = Modifier.semantics { heading() })
        Column(Modifier.weight(1f).padding(horizontal = scale.dp(14))) {
            Text(row.pinyin, fontSize = scale.sp(if (tall) 18 else 21), color = PompColors.CinnabarInk)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(10.dp).background(LentaColors.of(mark), RoundedCornerShape(3.dp)))
                Text(stringResource(when (mark) {
                    StoryMark.NEW -> R.string.hsk_course_stories_new
                    StoryMark.DUE -> R.string.hsk_course_stories_due
                    StoryMark.KNOWN -> R.string.hsk_course_stories_known
                }), fontSize = scale.sp(14, 13f), color = PompColors.InkSecondary, modifier = Modifier.padding(start = 6.dp))
            }
        }
        PlainButton(if (kept) Icons.Filled.Star else Icons.Filled.StarBorder, stringResource(R.string.hsk_course_stories_save),
            if (kept) PompColors.Gold else PompColors.CinnabarInk,
            Modifier.semantics { selected = kept }.testTag("stories-keep"), actions::keepWord)
    }
    Row(Modifier.fillMaxWidth().padding(start = 18.dp, end = 18.dp, top = scale.dp(if (tall) 2 else 8), bottom = scale.dp(6)),
        verticalAlignment = Alignment.CenterVertically) {
        Text(row.meaning, fontSize = scale.sp(if (tall) 16 else 19, if (tall) 15f else 0f), lineHeight = scale.sp(if (tall) 21 else 25, 20f),
            fontWeight = FontWeight.SemiBold, color = PompColors.Ink, modifier = Modifier.weight(1f).padding(end = 12.dp))
        PlainButton(Icons.AutoMirrored.Filled.VolumeUp, stringResource(R.string.hsk_course_listen), PompColors.CinnabarInk,
            Modifier, actions::say)
    }
    Talk(part, sheet.word, sheet.talk, scale, actions, tall, bottom, onTyping)
}

@Composable
private fun ColumnScope.LineSheet(
    part: StoryPartDto,
    sheet: StorySheet.Line,
    scale: StoryScale,
    actions: StoriesActions,
    tall: Boolean,
    hold: Modifier,
    bottom: Dp,
    onTyping: (Boolean) -> Unit,
) {
    val line = part.lines.getOrNull(sheet.line) ?: return
    Row(hold.fillMaxWidth().padding(start = 18.dp, end = 18.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        StoryOrb(Modifier.size(32.dp))
        Column(Modifier.weight(1f).padding(horizontal = 12.dp)) {
            Text(line.zh, style = HanziStyle, fontSize = scale.sp(19, 16f), lineHeight = scale.sp(25, 21f), color = PompColors.Ink)
            Text(line.tr, fontSize = 14.sp, lineHeight = 18.sp, color = PompColors.InkSecondary)
        }
        PlainButton(Icons.Filled.Close, stringResource(R.string.hsk_common_action_close), PompColors.InkSecondary, Modifier, actions::closeSheet)
    }
    HorizontalDivider(Modifier.padding(horizontal = 18.dp), color = PompColors.Divider)
    Talk(part, null, sheet.talk, scale, actions, tall, bottom, onTyping)
}

/** A sign without a card behind it, and still a full place for a finger; the sign itself ends where the row does. */
@Composable
private fun PlainButton(icon: ImageVector, label: String, tint: Color, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier.offset(x = 10.dp).size(48.dp).clip(CircleShape).clickable(role = Role.Button, onClick = onClick).semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) { Icon(icon, null, tint = tint, modifier = Modifier.size(28.dp)) }
}

// ---------- questions and answers ----------

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ColumnScope.Talk(
    part: StoryPartDto,
    word: String?,
    talk: StoryTalk,
    scale: StoryScale,
    actions: StoriesActions,
    tall: Boolean,
    bottom: Dp,
    onTyping: (Boolean) -> Unit,
) {
    val list = rememberLazyListState()
    LaunchedEffect(talk.said.size, talk.said.lastOrNull()) { if (talk.said.isNotEmpty()) list.animateScrollToItem(talk.said.lastIndex) }
    if (tall) LazyColumn(
        state = list,
        modifier = Modifier.weight(1f).fillMaxWidth().padding(horizontal = 18.dp).semantics { liveRegion = LiveRegionMode.Polite }.testTag("stories-log"),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) { itemsIndexed(talk.said) { index, one -> Box(Modifier.padding(top = if (index == 0) 8.dp else 0.dp)) { Bubble(part, word, one, scale, actions) } } }
    if (talk.ready.isNotEmpty()) FlowRow(
        Modifier.fillMaxWidth().padding(start = 18.dp, end = 18.dp, top = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        // Before a question both helpers of a word share one row.
        val side = if (word != null && !tall) Modifier.weight(1f) else Modifier
        talk.ready.forEach { ready ->
            Box(
                side.clip(RoundedCornerShape(22.dp)).border(1.5.dp, PompColors.CinnabarInk, RoundedCornerShape(22.dp))
                    .clickable(role = Role.Button) { actions.askReady(ready) }.heightIn(min = 48.dp).padding(horizontal = 15.dp, vertical = 6.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text(readyText(ready), color = PompColors.CinnabarInk, fontSize = scale.sp(15, 14f), lineHeight = scale.sp(19, 18f),
                    fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center)
            }
        }
    }
    Row(Modifier.fillMaxWidth().padding(start = 18.dp, end = 18.dp, top = 12.dp, bottom = 16.dp + bottom), verticalAlignment = Alignment.CenterVertically) {
        val hint = stringResource(R.string.hsk_course_stories_ask)
        BasicTextField(
            value = talk.draft,
            onValueChange = actions::draft,
            singleLine = true,
            textStyle = TextStyle(color = PompColors.Ink, fontSize = 16.sp),
            cursorBrush = SolidColor(PompColors.Cinnabar),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
            keyboardActions = KeyboardActions(onSend = { actions.ask() }),
            modifier = Modifier.weight(1f).onFocusChanged { onTyping(it.isFocused) }.semantics { contentDescription = hint }.testTag("stories-question"),
        ) { field ->
            Box(Modifier.heightIn(min = 50.dp).background(PompColors.Paper, RoundedCornerShape(25.dp))
                .border(1.5.dp, PompColors.Divider, RoundedCornerShape(25.dp)).padding(horizontal = 18.dp), contentAlignment = Alignment.CenterStart) {
                if (talk.draft.isEmpty()) Text(hint, color = PompColors.InkSecondary, fontSize = 16.sp, maxLines = 1)
                field()
            }
        }
        Box(
            Modifier.padding(start = 4.dp).size(50.dp).clip(CircleShape)
                .clickable(enabled = !talk.busy, role = Role.Button, onClick = actions::ask).testTag("stories-send"),
            contentAlignment = Alignment.Center,
        ) {
            Icon(Icons.AutoMirrored.Filled.Send, stringResource(R.string.assistant_send), modifier = Modifier.size(28.dp),
                tint = PompColors.CinnabarInk.copy(alpha = if (talk.busy) 0.45f else 1f))
        }
    }
}

@Composable
private fun readyText(ready: StoryReady): String = when (ready) {
    StoryReady.Remember -> stringResource(R.string.hsk_course_stories_remember)
    StoryReady.Explain -> stringResource(R.string.hsk_course_stories_explain)
    is StoryReady.Asked -> ready.question
}

@Composable
private fun Bubble(part: StoryPartDto, word: String?, said: StorySaid, scale: StoryScale, actions: StoriesActions) {
    val mine = when (said) {
        is StorySaid.Mine -> said.text
        is StorySaid.MineReady -> readyText(said.ready)
        else -> null
    }
    val size = scale.sp(15, 14f)
    val line = scale.sp(21, 19f)
    Row(Modifier.fillMaxWidth(), horizontalArrangement = if (mine != null) Arrangement.End else Arrangement.Start) {
        // The empty side says who speaks.
        if (mine != null) Box(Modifier.weight(0.14f))
        val shape = RoundedCornerShape(16.dp, 16.dp, if (mine != null) 6.dp else 16.dp, if (mine != null) 16.dp else 6.dp)
        Column(
            Modifier.widthIn(max = 420.dp).weight(0.86f, fill = false).background(if (mine != null) PompColors.Cinnabar else PompColors.CinnabarSoft, shape)
                .padding(horizontal = 12.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp),
        ) {
            when (said) {
                is StorySaid.Mine, is StorySaid.MineReady -> Text(mine.orEmpty(), color = PompColors.OnCinnabar, fontSize = size, lineHeight = line)
                StorySaid.Waiting -> Text("…", color = PompColors.InkSecondary, fontSize = 18.sp, modifier = Modifier.testTag("stories-waiting"))
                is StorySaid.Answer -> Text(marked(said.text), color = PompColors.Ink, fontSize = size, lineHeight = line)
                StorySaid.Failed -> Text(stringResource(R.string.hsk_course_stories_ai_failed), color = PompColors.Ink, fontSize = size, lineHeight = line)
                StorySaid.Limit -> Text(stringResource(R.string.hsk_course_stories_ai_limit), color = PompColors.Ink, fontSize = size, lineHeight = line)
                StorySaid.Characters -> Characters(part, word.orEmpty(), scale)
                is StorySaid.Try -> SmallTry(part, word.orEmpty(), said, scale, actions)
            }
        }
        if (mine == null) Box(Modifier.weight(0.14f))
    }
}

/** `**so**` of an AI answer. */
internal fun marked(text: String): AnnotatedString = buildAnnotatedString {
    text.split("**").forEachIndexed { index, piece ->
        if (index % 2 == 1) withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(piece) } else append(piece)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Characters(part: StoryPartDto, word: String, scale: StoryScale) {
    word.forEach { char ->
        val note = part.chars[char.toString()] ?: return@forEach
        FlowRow(horizontalArrangement = Arrangement.spacedBy(9.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(char.toString(), style = HanziStyle, fontSize = scale.sp(28), color = PompColors.Ink)
            val middle = Modifier.align(Alignment.CenterVertically)
            if (note.parts.isEmpty()) Text(note.hint, color = PompColors.Ink, fontSize = scale.sp(15, 14f), modifier = middle)
            note.parts.forEachIndexed { index, piece ->
                if (index > 0) Text("+", color = PompColors.InkSecondary, fontSize = 14.sp, modifier = middle)
                Row(middle.background(PompColors.CardSurface, RoundedCornerShape(11.dp)).padding(horizontal = 9.dp, vertical = 2.dp),
                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text(piece.firstOrNull().orEmpty(), style = HanziStyle, fontSize = 18.sp, color = PompColors.Ink)
                    Text(piece.lastOrNull().orEmpty(), fontSize = 13.5.sp, color = PompColors.Ink)
                }
            }
        }
    }
    if (word.length > 1) Text(buildAnnotatedString {
        withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(word) }
        append(" · " + part.words[word]?.meaning.orEmpty())
    }, color = PompColors.Ink, fontSize = scale.sp(15, 14f))
}

@Composable
private fun SmallTry(part: StoryPartDto, word: String, attempt: StorySaid.Try, scale: StoryScale, actions: StoriesActions) {
    val row = part.words[word] ?: return
    val notes = word.mapNotNull { part.chars[it.toString()] }
    val size = scale.sp(15, 14f)
    (notes.firstOrNull { it.parts.isNotEmpty() } ?: notes.firstOrNull())?.let { Text(it.hint, color = PompColors.Ink, fontSize = size, lineHeight = scale.sp(21, 19f)) }
    if (row.example.size == 3) Column {
        Text(row.example[0], style = HanziStyle, fontSize = scale.sp(17, 16f), color = PompColors.Ink)
        Text(row.example[2], fontSize = size, color = PompColors.Ink)
    }
    if (attempt.options.isEmpty()) return
    val question = stringResource(R.string.hsk_course_stories_yourself)
    Text(buildAnnotatedString {
        append(question.substringBefore("{word}"))
        withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(word) }
        append(question.substringAfter("{word}", ""))
    }, color = PompColors.Ink, fontSize = size)
    Options(attempt.options, right = attempt.chosen?.let { attempt.options.indexOf(row.gloss) }, chosen = attempt.chosen, scale, actions::tryOption,
        paper = PompColors.CardSurface, ink = PompColors.Ink)
}

// ---------- settings ----------

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SettingsSheet(state: StoriesUiState, scale: StoryScale, actions: StoriesActions, hold: Modifier, bottom: Dp) {
    val card = state.card ?: return
    Row(hold.fillMaxWidth().padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(card.title, fontSize = 18.sp, lineHeight = 23.sp, fontWeight = FontWeight.Bold, color = PompColors.Ink, modifier = Modifier.weight(1f).semantics { heading() })
        PlainButton(Icons.Filled.Close, stringResource(R.string.hsk_common_action_close), PompColors.InkSecondary, Modifier, actions::closeSheet)
    }
    Column(Modifier.verticalScroll(rememberScrollState()).padding(start = 18.dp, end = 18.dp, bottom = 16.dp + bottom)) {
        val look = state.look
        LookSwitch(R.string.hsk_course_stories_pinyin, look.pinyin, scale) { on -> actions.changeLook { it.copy(pinyin = on) } }
        LookSwitch(R.string.hsk_course_stories_gloss, look.gloss, scale) { on -> actions.changeLook { it.copy(gloss = on) } }
        LookSwitch(R.string.hsk_course_stories_translation, look.translation, scale) { on -> actions.changeLook { it.copy(translation = on) } }
        SettingRow(stringResource(R.string.hsk_course_stories_speed), scale) {
            listOf("0.5×" to 0.5f, "0.75×" to 0.75f, "1×" to 1f).forEach { (name, speed) ->
                Pick(name, look.speed == speed) { actions.changeLook { it.at(speed) } }
            }
        }
        // The parts stay behind their dots until they are asked for: a long series would fill the sheet.
        val now = state.part?.part ?: card.next ?: card.parts.firstOrNull()
        var all by remember(card.series) { mutableStateOf(false) }
        val parts = stringResource(R.string.hsk_course_stories_part)
        SettingRow(parts, scale, line = !all) {
            if (!all && now != null) Pick(now.toString(), chosen = true) { all = true }
            if (card.parts.size > 1) Pick("…", chosen = false, label = parts, open = all) { all = !all }
        }
        if (all) {
            FlowRow(Modifier.fillMaxWidth().padding(bottom = 10.dp).testTag("stories-parts"), horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)) {
                card.parts.forEach { part ->
                    Pick(part.toString(), part == now, enabled = part == now || part == card.next || part in card.done) { actions.choosePart(part) }
                }
            }
            HorizontalDivider(color = PompColors.Divider)
        }
        if (!card.credit.isNullOrBlank()) Text(stringResource(R.string.hsk_course_stories_source).replace("{name}", card.credit), fontSize = 13.sp, lineHeight = 18.sp,
            color = PompColors.InkSecondary, textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth().padding(top = 12.dp))
    }
}

@Composable
private fun LookSwitch(label: Int, on: Boolean, scale: StoryScale, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().toggleable(on, role = Role.Switch, onValueChange = onChange).heightIn(min = maxOf(48.dp, scale.dp(54))),
        verticalAlignment = Alignment.CenterVertically) {
        Text(stringResource(label), fontSize = 16.sp, fontWeight = FontWeight.SemiBold, color = PompColors.Ink, modifier = Modifier.weight(1f).padding(end = 12.dp))
        androidx.compose.material3.Switch(checked = on, onCheckedChange = null, colors = androidx.compose.material3.SwitchDefaults.colors(
            checkedTrackColor = Color(0xFF23875A), checkedThumbColor = Color.White, uncheckedTrackColor = Color(0xFF8D8374), uncheckedThumbColor = Color.White,
            uncheckedBorderColor = Color.Transparent))
    }
    HorizontalDivider(color = PompColors.Divider)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SettingRow(label: String, scale: StoryScale, line: Boolean = true, content: @Composable () -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = maxOf(48.dp, scale.dp(54))).padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label, fontSize = 16.sp, fontWeight = FontWeight.SemiBold, color = PompColors.Ink, modifier = Modifier.padding(end = 12.dp))
        FlowRow(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.End), verticalArrangement = Arrangement.spacedBy(6.dp)) { content() }
    }
    if (line) HorizontalDivider(color = PompColors.Divider)
}

@Composable
private fun Pick(text: String, chosen: Boolean, enabled: Boolean = true, label: String? = null, open: Boolean? = null, onClick: () -> Unit) {
    Box(
        Modifier.clip(RoundedCornerShape(14.dp)).background(if (chosen) PompColors.Ink else PompColors.CinnabarSoft)
            .clickable(enabled = enabled, role = if (open == null) Role.RadioButton else Role.Button, onClick = onClick)
            .semantics {
                if (open == null) selected = chosen
                if (label != null) contentDescription = label
                if (open == true) collapse { onClick(); true } else if (open == false) expand { onClick(); true }
            }
            .defaultMinSize(minWidth = 48.dp, minHeight = 48.dp).padding(horizontal = 10.dp),
        contentAlignment = Alignment.Center,
    ) { Text(text, fontSize = 15.sp, fontWeight = FontWeight.Bold, color = (if (chosen) PompColors.CardSurface else PompColors.Ink).copy(alpha = if (enabled) 1f else 0.4f)) }
}
