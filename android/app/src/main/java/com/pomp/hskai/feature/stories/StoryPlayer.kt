package com.pomp.hskai.feature.stories

import android.content.Context
import androidx.annotation.OptIn
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.database.StandaloneDatabaseProvider
import androidx.media3.datasource.DataSource
import androidx.media3.datasource.DataSpec
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.datasource.TransferListener
import androidx.media3.datasource.cache.CacheDataSource
import androidx.media3.datasource.cache.CacheWriter
import androidx.media3.datasource.cache.ContentMetadata
import androidx.media3.datasource.cache.LeastRecentlyUsedCacheEvictor
import androidx.media3.datasource.cache.SimpleCache
import androidx.media3.exoplayer.DefaultLoadControl
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import java.io.File
import java.io.IOException
import java.util.concurrent.atomic.AtomicLong
import kotlinx.coroutines.CoroutineStart
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** One film at a time, in seconds. The rules of Lenta are in [StoriesViewModel]; this only plays. */
interface StoryPlayer {
    /** Where the film stands. */
    val at: Float

    /** Up to where it is here without a gap. */
    val loadedTo: Float

    /** Grows with every byte that arrives. */
    val received: Long

    /** What the picture is drawn from; null in a test. */
    val screen: Player? get() = null

    fun open(url: String?, at: Float)
    fun play()
    fun pause()
    fun seek(at: Float)
    fun speed(value: Float)
    fun release()

    interface Listener {
        /** The first picture of the film is on the screen. */
        fun onPicture()
        fun onRolling()

        /** It should play and has nothing to show. */
        fun onStanding()

        /** The phone has stopped it: a call, headphones that were pulled out. */
        fun onStopped()
        fun onEnded()
        fun onFailed()
    }
}

/** The films of Lenta on the device. */
interface StoryStore {
    /** The whole film is here. */
    fun has(url: String): Boolean

    /** Brings the whole film, or only its first [bytes]. Bytes a millisecond, or null when nothing came. */
    suspend fun bring(url: String, bytes: Long? = null): Long?
    fun forget(url: String)
}

/** At most [LIMIT_BYTES] on the disk; the oldest leave first, and the phone may clear it all. */
@OptIn(UnstableApi::class)
class StoryMedia(context: Context) : StoryStore {
    internal val received = AtomicLong()

    private val cache = SimpleCache(
        File(context.applicationContext.cacheDir, "stories"),
        LeastRecentlyUsedCacheEvictor(LIMIT_BYTES),
        StandaloneDatabaseProvider(context.applicationContext),
    )

    internal val source: CacheDataSource.Factory = CacheDataSource.Factory()
        .setCache(cache)
        .setUpstreamDataSourceFactory(
            DefaultHttpDataSource.Factory()
                .setConnectTimeoutMs(TIMEOUT_MILLIS)
                .setReadTimeoutMs(TIMEOUT_MILLIS)
                .setTransferListener(object : TransferListener {
                    override fun onTransferInitializing(source: DataSource, spec: DataSpec, isNetwork: Boolean) = Unit
                    override fun onTransferStart(source: DataSource, spec: DataSpec, isNetwork: Boolean) = Unit
                    override fun onTransferEnd(source: DataSource, spec: DataSpec, isNetwork: Boolean) = Unit
                    override fun onBytesTransferred(source: DataSource, spec: DataSpec, isNetwork: Boolean, bytes: Int) {
                        received.addAndGet(bytes.toLong())
                    }
                }),
        )
        // A full disk costs the copy on the device, never the film.
        .setFlags(CacheDataSource.FLAG_IGNORE_CACHE_ON_ERROR)

    override fun has(url: String): Boolean {
        val length = ContentMetadata.getContentLength(cache.getContentMetadata(url))
        return length > 0 && cache.isCached(url, 0, length)
    }

    override suspend fun bring(url: String, bytes: Long?): Long? = coroutineScope {
        if (has(url)) return@coroutineScope null
        var fresh = 0L
        val spec = DataSpec.Builder().setUri(url).setLength(bytes ?: C.LENGTH_UNSET.toLong()).build()
        val writer = CacheWriter(source.createDataSource(), spec, null) { _, _, more -> fresh += more }
        // The writer blocks its thread, so it is told to stop from outside.
        val stop = launch(start = CoroutineStart.UNDISPATCHED) { try { awaitCancellation() } finally { writer.cancel() } }
        val began = System.nanoTime()
        try {
            withContext(Dispatchers.IO) { writer.cache() }
            (fresh / ((System.nanoTime() - began) / 1_000_000).coerceAtLeast(1)).takeIf { fresh > 0 }
        } catch (_: IOException) {
            null // It plays from the host then.
        } finally {
            stop.cancel()
        }
    }

    override fun forget(url: String) {
        runCatching { cache.removeResource(url) }
    }

    private companion object {
        const val LIMIT_BYTES = 64L * 1024 * 1024
        const val TIMEOUT_MILLIS = 10_000
    }
}

@OptIn(UnstableApi::class)
class ExoStoryPlayer(
    context: Context,
    private val media: StoryMedia,
    private val listener: StoryPlayer.Listener,
) : StoryPlayer {
    private val player = ExoPlayer.Builder(context.applicationContext)
        .setMediaSourceFactory(DefaultMediaSourceFactory(media.source))
        .setLoadControl(
            // It starts with what has arrived, and a part of half a minute is loaded whole while it plays.
            DefaultLoadControl.Builder()
                .setBufferDurationsMs(BUFFER_MILLIS, BUFFER_MILLIS, START_WITH_MILLIS, GO_ON_WITH_MILLIS)
                .build(),
        )
        .setAudioAttributes(
            AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(),
            true,
        )
        .setHandleAudioBecomingNoisy(true)
        .build()

    init {
        player.addListener(object : Player.Listener {
            override fun onRenderedFirstFrame() = listener.onPicture()

            override fun onIsPlayingChanged(isPlaying: Boolean) {
                when {
                    isPlaying -> listener.onRolling()
                    player.playbackState == Player.STATE_READY -> listener.onStopped()
                }
            }

            override fun onPlaybackStateChanged(state: Int) {
                if (state == Player.STATE_ENDED) listener.onEnded()
                else if (state == Player.STATE_BUFFERING && player.playWhenReady) listener.onStanding()
            }

            override fun onPlayerError(error: PlaybackException) = listener.onFailed()
        })
    }

    override val screen: Player get() = player
    override val at: Float get() = player.currentPosition / 1000f
    override val loadedTo: Float get() = player.bufferedPosition / 1000f
    override val received: Long get() = media.received.get()

    override fun open(url: String?, at: Float) {
        if (url == null) {
            player.stop()
            player.clearMediaItems()
        } else {
            player.setMediaItem(MediaItem.fromUri(url), (at * 1000).toLong())
            player.prepare()
        }
    }

    override fun play() = player.play()
    override fun pause() = player.pause()
    override fun seek(at: Float) = player.seekTo((at * 1000).toLong())
    override fun speed(value: Float) = player.setPlaybackSpeed(value)
    override fun release() = player.release()

    private companion object {
        const val BUFFER_MILLIS = 120_000
        const val START_WITH_MILLIS = 700
        const val GO_ON_WITH_MILLIS = 1_500
    }
}
