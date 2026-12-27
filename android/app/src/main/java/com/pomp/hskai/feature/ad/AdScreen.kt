package com.pomp.hskai.feature.ad

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LifecycleStartEffect
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import coil.compose.AsyncImagePainter
import coil.compose.rememberAsyncImagePainter
import coil.request.ImageRequest
import com.pomp.hskai.R
import com.pomp.hskai.feature.ad.scene.ShopSceneWindow
import com.pomp.hskai.feature.stories.StoryMedia

/**
 * An ad in either of its two places, in the look of the video that gives a
 * lesson back (owner, 2026-12-28): the picture over the whole window, a ring
 * that becomes the cross, the sound of a video and the ad's link.
 *
 * The learner keeps seeing the app until a picture is loaded, and one that
 * cannot be shown is left out silently: an ad is never a wall.
 */
@Composable
fun AdScreen(
    state: AdUiState,
    media: StoryMedia,
    model: AdViewModel,
    onOpenLink: (String) -> Unit,
    onPractice: () -> Unit,
) {
    val offer = state.offer
    if (state.unavailable || state.finished) return
    if (offer != null) {
        ShopSceneWindow(
            offer = offer, onShown = model::onShown, onBroken = model::onBroken,
            onOpen = { model.onLeave("link"); onOpenLink(offer.linkUrl) },
            onPractice = { model.onLeave("practice"); onPractice() },
            onClose = { model.onLeave() },
        )
        return
    }
    val ad = state.ad
    val mediaUrl = state.mediaUrl
    if (state.isLoading || ad == null || mediaUrl == null) return

    val link = ad.linkUrl?.takeIf { it.isNotBlank() }
    val label = link?.let { ad.buttonText?.takeIf(String::isNotBlank) ?: stringResource(R.string.ad_learn_more) }
    val part by animateFloatAsState(state.progress, tween(1_000, easing = LinearEasing), label = "ad-ring")
    val leave = { if (state.canContinue) model.onLeave() }

    if (ad.mediaType == "photo") {
        val painter = rememberAsyncImagePainter(
            ImageRequest.Builder(LocalContext.current).data(mediaUrl).size(MAX_WIDTH, MAX_HEIGHT).build(),
        )
        val picture = painter.state
        LaunchedEffect(picture) {
            if (picture is AsyncImagePainter.State.Error) model.onBroken()
        }
        if (picture !is AsyncImagePainter.State.Success) return
        CountWhileSeen(model::onShown, model::onHidden)
        FilmWindow(onBack = leave) {
            FilmScreen(
                part = part, seconds = state.requiredSeconds, playing = true, closable = state.canContinue, muted = null,
                linkText = label, onToggle = {}, onSound = {}, onLink = { model.onLinkOpened(); link?.let(onOpenLink) }, onClose = leave,
            ) { Image(painter, ad.title.ifBlank { null }, Modifier.fillMaxSize(), contentScale = ContentScale.Fit) }
        }
    } else {
        var playing by remember { mutableStateOf(true) }
        // A video that comes by itself starts silent; the learner turns the sound on.
        var muted by remember { mutableStateOf(true) }
        val player = rememberAdPlayer(mediaUrl, media, onPlaying = { playing = it }, onBroken = model::onBroken)
        CountWhileSeen(model::onShown, model::onHidden)
        FilmWindow(onBack = leave) {
            FilmScreen(
                part = part, seconds = state.requiredSeconds, playing = playing, closable = state.canContinue, muted = muted,
                linkText = label,
                onToggle = { if (player.isPlaying) player.pause() else player.play() },
                onSound = { muted = !muted; player.volume = if (muted) 0f else 1f },
                onLink = { player.pause(); model.onLinkOpened(); link?.let(onOpenLink) }, onClose = leave,
            ) { FilmPicture(player) }
        }
    }
}

@Composable
private fun CountWhileSeen(onShown: () -> Unit, onHidden: () -> Unit) = LifecycleStartEffect(Unit) {
    onShown()
    onStopOrDispose { onHidden() }
}

/** Large enough for any phone; the server keeps the pictures small. */
private const val MAX_WIDTH = 1_440
private const val MAX_HEIGHT = 3_200

@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
@Composable
private fun rememberAdPlayer(url: String, media: StoryMedia, onPlaying: (Boolean) -> Unit, onBroken: () -> Unit): ExoPlayer {
    val context = LocalContext.current
    val broken by rememberUpdatedState(onBroken)
    val player = remember(url) {
        // The file comes once and then plays from the phone, as in Lenta.
        ExoPlayer.Builder(context).setMediaSourceFactory(DefaultMediaSourceFactory(media.source)).build().apply {
            volume = 0f
            repeatMode = Player.REPEAT_MODE_ONE
            addListener(object : Player.Listener {
                // Buffering is not a pause: the play button is only for a video that waits for the learner.
                override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) = onPlaying(playWhenReady)
                override fun onPlayerError(error: PlaybackException) = broken()
            })
            setMediaItem(MediaItem.fromUri(url))
            playWhenReady = true
            prepare()
        }
    }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(player, lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) player.pause() }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer); player.release() }
    }
    return player
}
