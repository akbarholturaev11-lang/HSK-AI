package com.pomp.hskai.feature.limit

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.SystemClock
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import com.pomp.hskai.BuildConfig
import com.pomp.hskai.HskAiApplication
import com.pomp.hskai.R
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.core.network.MediaUrl
import com.pomp.hskai.core.network.apiCall
import com.pomp.hskai.data.api.ProOfferVideoDto
import com.pomp.hskai.feature.ad.FilmPicture
import com.pomp.hskai.feature.ad.FilmScreen
import com.pomp.hskai.feature.ad.FilmWindow
import kotlinx.coroutines.delay
import kotlinx.serialization.Serializable
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.Header
import retrofit2.http.POST

/** One step at a time: the video that starts, or the viewing that ended. */
@Serializable
data class RestoreStep(val video: String? = null, val view_id: Int? = null)

@Serializable
data class RestoreReply(val ok: Boolean = false, val view_id: Int = 0)

/** Compiled only into Direct: `{"video"}` starts the server's clock, `{"view_id"}` asks for the lesson. */
interface LimitRestoreApi {
    @POST("api/v3/android/limits/restore")
    suspend fun restoreLesson(@Header("Authorization") auth: String, @Body body: RestoreStep): Response<RestoreReply>
}

class LimitRestoreRepository(
    private val api: LimitRestoreApi,
    private val token: suspend () -> ApiResult<String>,
    private val expired: suspend () -> Unit = {},
    private val pause: Long = 2_500,
) {
    /** The viewing the server opened, or null when it refused. */
    suspend fun begin(video: String): Int? = ask(RestoreStep(video = video))?.view_id?.takeIf { it > 0 }

    /** True once the lesson is back. The server refuses a viewing shorter than the video. */
    suspend fun finish(viewId: Int): Boolean = ask(RestoreStep(view_id = viewId)) != null

    /** No network, or a clock a moment behind, is asked again; every other refusal is final. */
    private suspend fun ask(body: RestoreStep): RestoreReply? {
        while (true) {
            val result = when (val auth = token()) {
                is ApiResult.Failure -> auth
                is ApiResult.Success -> apiCall { api.restoreLesson("Bearer ${auth.value}", body) }
            }
            if (result is ApiResult.Success) return result.value.takeIf { it.ok }
            val error = (result as ApiResult.Failure).error
            if (error is ApiError.SessionExpired) expired()
            val again = error is ApiError.Offline || error is ApiError.Timeout ||
                (error as? ApiError.Server)?.code == "restore_too_early"
            if (!again) return null
            delay(pause)
        }
    }
}

private val SHOP_FILE = Regex("https://[A-Za-z0-9.-]+/[^\\s?#]+")

internal data class Film(val id: String, val url: String, val seconds: Int, val link: String?, val linkText: String?)

/**
 * Null for anything this app may not play. An ad's file lies on our own host; a product's file lies
 * on the Shop's, and the server names it only from the catalogue the Shop signed.
 */
internal fun ProOfferVideoDto.film(origin: String = BuildConfig.API_ORIGIN): Film? {
    val url = (if (id.startsWith("ad:")) MediaUrl.resolve(mediaUrl, origin) else mediaUrl.takeIf(SHOP_FILE::matches))
        ?: return null
    if (id.isBlank() || durationSeconds <= 0) return null
    return Film(id, url, durationSeconds, linkUrl?.takeIf { it.startsWith("https://") }, buttonText?.takeIf(String::isNotBlank))
}

/** The advertiser's video over the whole window. Only the seconds that really play are counted. */
@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
@Composable
internal fun RestoreVideo(
    film: Film,
    repository: LimitRestoreRepository,
    onLeave: () -> Unit,
    onBroken: () -> Unit,
    onRestored: () -> Unit,
) {
    val context = LocalContext.current
    val broken by rememberUpdatedState(onBroken)
    var playing by remember { mutableStateOf(false) }
    var played by remember { mutableLongStateOf(0L) }
    var view by remember { mutableStateOf<Int?>(null) }
    var restored by remember { mutableStateOf(false) }
    var still by remember { mutableStateOf(false) }
    // Seen to its end once, it is watched: a break in a second round takes nothing away.
    var whole by remember { mutableStateOf(false) }
    var stopped by remember { mutableStateOf(false) }
    val running = playing || stopped
    var muted by remember { mutableStateOf(false) }
    val watched = played >= film.seconds * 1000L
    val player = remember {
        // The file comes once and then plays from the phone, as in Lenta.
        ExoPlayer.Builder(context).apply {
            (context.applicationContext as? HskAiApplication)?.let { setMediaSourceFactory(DefaultMediaSourceFactory(it.storyMedia.source)) }
        }.build().apply {
            setAudioAttributes(AudioAttributes.Builder().setUsage(C.USAGE_MEDIA)
                .setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(), true)
            repeatMode = Player.REPEAT_MODE_ONE
            addListener(object : Player.Listener {
                override fun onIsPlayingChanged(isPlaying: Boolean) { playing = isPlaying }
                override fun onMediaItemTransition(mediaItem: MediaItem?, reason: Int) {
                    if (reason == Player.MEDIA_ITEM_TRANSITION_REASON_REPEAT) whole = true
                }
                override fun onPlayerError(error: PlaybackException) {
                    if (whole) stopped = true else if (!restored) broken()
                }
            })
            setMediaItem(MediaItem.fromUri(film.url))
            playWhenReady = true
            prepare()
        }
    }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) player.pause() }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer); player.release() }
    }
    LaunchedEffect(running, watched) {
        var last = SystemClock.elapsedRealtime()
        while (running && !watched) {
            delay(200)
            val now = SystemClock.elapsedRealtime()
            played += (now - last).coerceAtMost(500)
            last = now
        }
    }
    // A video that stands still for a while must not hold the learner: the cross comes without the lesson.
    LaunchedEffect(running, watched) {
        still = false
        if (!running || watched) { delay(5_000); still = true }
    }
    LaunchedEffect(Unit) { view = repository.begin(film.id).also { if (it == null) broken() } }
    LaunchedEffect(view, watched) {
        val id = view
        if (id != null && watched && !restored) if (repository.finish(id)) {
            restored = true
            player.repeatMode = Player.REPEAT_MODE_OFF // it stops on its last picture
        } else broken()
    }
    val leave = { if (restored) onRestored() else onLeave() }
    FilmWindow(onBack = leave) {
        FilmScreen(
            part = (played / (film.seconds * 1000f)).coerceIn(0f, 1f), seconds = film.seconds,
            playing = running || restored, closable = restored || still, muted = muted,
            linkText = if (film.link == null) null else film.linkText ?: stringResource(R.string.hsk_course_pro_offer_watch_link),
            onSound = { muted = !muted; player.volume = if (muted) 0f else 1f },
            onToggle = { if (player.isPlaying) player.pause() else player.play() },
            onLink = {
                player.pause()
                try {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(film.link)))
                } catch (_: ActivityNotFoundException) { }
            },
            onClose = leave,
        ) { FilmPicture(player) }
    }
}
