package com.pomp.hskai.feature.stories

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.pomp.hskai.HskAiApplication
import com.pomp.hskai.core.diagnostics.DiagFeature
import com.pomp.hskai.core.diagnostics.Diagnostics
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.repository.CourseRepository
import com.pomp.hskai.feature.limit.LimitGate
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.first
import kotlinx.serialization.json.Json

/** Lenta with its player, its files and its place in the app. */
@Composable
fun StoriesHost(
    app: HskAiApplication,
    owner: ViewModelStoreOwner,
    language: String,
    level: String,
    offline: Boolean,
    limit: LimitGate,
    onBack: () -> Unit,
    onOpenTraining: () -> Unit,
    /** The server has nothing for this learner now, or has closed Lenta. */
    onNothing: (closed: Boolean) -> Unit,
    modifier: Modifier = Modifier,
) {
    // The texts come in one language, so another language is another Lenta.
    val model: StoriesViewModel = viewModel(
        viewModelStoreOwner = owner,
        key = "stories-$language",
        factory = StoriesViewModel.Factory(app.storiesRepository, storyTools(app), language),
    )
    val state by model.state.collectAsStateWithLifecycle()
    val screen by model.playerOnScreen.collectAsStateWithLifecycle()

    DisposableEffect(model) {
        model.onCourseChanged(level)
        model.enter()
        onDispose { model.leave() }
    }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(model, lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_STOP) model.hide() }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(model, offline) { if (!offline) model.online() }
    // Pro opened: the part that was closed for today plays now.
    LaunchedEffect(model, limit.state.accessActive) { if (limit.state.accessActive && state.panel is StoryPanel.Limit) model.opened() }
    val nothing by rememberUpdatedState(onNothing)
    LaunchedEffect(state.empty, state.closed) { if (state.empty || state.closed) nothing(state.closed) }

    StoriesScreen(
        state = state,
        at = model.at,
        loadedTo = model.loadedTo,
        notices = model.notices,
        screen = screen?.screen,
        actions = model,
        limit = limit,
        onBack = onBack,
        onOpenTraining = onOpenTraining,
        modifier = modifier,
    )
}

private val LookJson = Json { ignoreUnknownKeys = true }

private fun storyTools(app: HskAiApplication) = StoryTools(
    player = { listener -> ExoStoryPlayer(app, app.storyMedia, listener) },
    store = app.storyMedia,
    connection = { connection(app) },
    readLook = {
        app.appSettings.storyLook.first()?.let { runCatching { LookJson.decodeFromString<StoryLook>(it) }.getOrNull() } ?: StoryLook()
    },
    writeLook = { app.appSettings.setStoryLook(LookJson.encodeToString(StoryLook.serializer(), it)) },
    say = { pieces -> say(app, pieces) },
    stopSaying = app.lessonAudioPlayer::release,
    report = { failure, site -> Diagnostics.report(Diagnostics.scope(), DiagFeature.STORY_SERIES, failure, site) },
)

/** What the phone knows of its own connection; only its word, nothing is measured here. */
private fun connection(context: Context): StoryConnection {
    val manager = context.getSystemService(ConnectivityManager::class.java) ?: return StoryConnection()
    return runCatching {
        val now = manager.activeNetwork?.let(manager::getNetworkCapabilities)
        StoryConnection(
            online = now?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true,
            saving = manager.isActiveNetworkMetered && manager.restrictBackgroundStatus == ConnectivityManager.RESTRICT_BACKGROUND_STATUS_ENABLED,
            weak = now != null && now.linkDownstreamBandwidthKbps in 1..WEAK_KBPS,
        )
    }.getOrDefault(StoryConnection())
}

private const val WEAK_KBPS = 1_000

/** A word made of several dictionary words is one sound: their recordings follow each other in one file. */
private suspend fun say(app: HskAiApplication, pieces: List<String>) {
    try {
        val sound = spoken(app.courseRepository, pieces) ?: return
        app.lessonAudioPlayer.play(sound)
    } catch (stopped: CancellationException) {
        throw stopped
    } catch (_: Exception) {
        // The word and its meaning stay on the screen without the sound.
    }
}

private suspend fun spoken(course: CourseRepository, pieces: List<String>): ByteArray? {
    val sounds = pieces.map { (course.ttsAudio(it) as? ApiResult.Success)?.value ?: return null }
    // Only MP3 can be joined; a WAV has its length written at the start.
    if (sounds.size > 1 && sounds.any(::isWav)) return (course.ttsAudio(pieces.joinToString("")) as? ApiResult.Success)?.value
    return joined(sounds)
}

internal fun isWav(sound: ByteArray) = sound.size > 4 && String(sound, 0, 4, Charsets.ISO_8859_1) == "RIFF"

internal fun joined(sounds: List<ByteArray>): ByteArray = sounds.fold(ByteArray(0)) { all, one -> all + one }
