package com.pomp.hskai.feature.ad

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.pomp.hskai.BuildConfig
import com.pomp.hskai.core.diagnostics.DiagFailure
import com.pomp.hskai.core.diagnostics.DiagFeature
import com.pomp.hskai.core.diagnostics.DiagSite
import com.pomp.hskai.core.diagnostics.Diagnostics
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.core.network.MediaUrl
import com.pomp.hskai.core.settings.AppSettings
import com.pomp.hskai.data.api.AndroidAdDto
import com.pomp.hskai.data.api.AndroidAdViewRequest
import com.pomp.hskai.data.api.SHOP_SCENE_FORMAT
import com.pomp.hskai.data.api.ShopOfferDto
import com.pomp.hskai.data.repository.FeatureRepository
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import java.time.OffsetDateTime

data class AdUiState(
    /** Placement determines presentation: immersive lesson-end or centered popup. */
    val placement: String = "screen_center",
    val isLoading: Boolean = true,
    val ad: AndroidAdDto? = null,
    /** A Shop product with its own screen; then there is no ad. */
    val offer: ShopOfferDto? = null,
    /** Absolute, origin-checked media URL. Null means there is nothing to play. */
    val mediaUrl: String? = null,
    val requiredSeconds: Int = AdWatch.DEFAULT_SECONDS,
    val elapsedSeconds: Int = 0,
    val isFinishing: Boolean = false,
    /** The ad is done with; the caller may close the screen. */
    val finished: Boolean = false,
    /** No ad to show. An ordinary outcome, not a failure. */
    val unavailable: Boolean = false,
    val error: ApiError? = null,
) {
    val canContinue: Boolean get() = AdWatch.canContinue(elapsedSeconds, requiredSeconds)
    val remainingSeconds: Int get() = AdWatch.remainingSeconds(elapsedSeconds, requiredSeconds)
    val progress: Float get() = AdWatch.progress(elapsedSeconds, requiredSeconds)
}

/**
 * Drives what one place shows: a product's screen, an ad, or nothing.
 *
 * The server alone decides which, for whom and how often, for the account and
 * not for the phone. Until the moment it names there is nothing to ask for, so
 * [quietUntil] saves the request. Whatever is shown unlocks nothing.
 *
 * @param placement `lesson_end` or `screen_center`; the server refuses others.
 * @param adsStarted false before the first limit screen: then only a product
 *   may come, never an ordinary ad.
 */
class AdViewModel(
    private val repository: FeatureRepository,
    private val placement: String,
    private val lessonOrder: Int = 0,
    private val adsStarted: Boolean = true,
    private val quietUntil: suspend () -> Long = { 0L },
    private val beQuietUntil: suspend (Long) -> Unit = {},
    private val now: () -> Long = System::currentTimeMillis,
    private val failed: (DiagSite) -> Unit = {},
) : ViewModel() {

    private val _state = MutableStateFlow(AdUiState(placement = placement))
    val state: StateFlow<AdUiState> = _state.asStateFlow()

    private var ticker: Job? = null
    private var adId: Int = 0
    private var viewId: Int? = null
    private var shown: Job? = null

    init {
        load()
    }

    fun load() {
        ticker?.cancel()
        adId = 0
        _state.value = AdUiState(placement = placement)
        viewModelScope.launch {
            if (now() < quietUntil()) return@launch nothing()
            // A missing ad is not a broken screen: the caller simply carries on.
            // Nor does the course wait for it: the next part's sheet comes after the answer.
            val listing = withTimeoutOrNull(ASK_MILLIS) { (repository.ads(placement) as? ApiResult.Success)?.value }
                ?: return@launch nothing()
            val offer = listing.offer?.takeIf { it.scene.format in 1..SHOP_SCENE_FORMAT && it.scene.layers.isNotEmpty() }
            if (offer != null) {
                _state.update { it.copy(isLoading = false, offer = offer) }
                return@launch
            }
            val ads = if (adsStarted) listing.ads else emptyList()
            rest(listing.againAt, empty = ads.isEmpty())
            val (ad, mediaUrl) = ads.firstNotNullOfOrNull { ad ->
                MediaUrl.resolve(ad.mediaUrl, BuildConfig.API_ORIGIN)?.let { ad to it }
            } ?: return@launch nothing()
            adId = ad.id
            _state.update {
                it.copy(
                    isLoading = false,
                    ad = ad,
                    mediaUrl = mediaUrl,
                    // The server says how long before this may be closed. The
                    // creative's own duration is only the fallback.
                    requiredSeconds = AdWatch.requiredSeconds(
                        fromServer = ad.skipAfterSeconds,
                        fromCreative = ad.durationSeconds,
                    ),
                )
            }
        }
    }

    private fun nothing() = _state.update { it.copy(isLoading = false, unavailable = true) }

    /** The server's moment, never further than a day and a bit away; its silence costs a new learner one hour. */
    private suspend fun rest(againAt: String?, empty: Boolean) {
        val named = againAt?.let { runCatching { OffsetDateTime.parse(it).toInstant().toEpochMilli() }.getOrNull() }
        val until = named ?: if (empty) now() + UNNAMED_REST_MILLIS else return
        beQuietUntil(until.coerceAtMost(now() + LONGEST_REST_MILLIS))
    }

    /** The ad is on the screen: its seconds count while it can be seen, until the learner leaves it. */
    fun onShown() {
        if (ticker?.isActive == true) return
        val offer = _state.value.offer
        // The pauses between two cards run from the moment the first is seen.
        if (offer != null && shown == null) shown = viewModelScope.launch { reportShown(offer.ref) }
        ticker = viewModelScope.launch {
            while (isActive && !_state.value.isFinishing) {
                delay(1_000)
                _state.update { it.copy(elapsedSeconds = it.elapsedSeconds + 1) }
            }
        }
    }

    /** The learner went to the ad's link or to another app. */
    fun onHidden() {
        ticker?.cancel()
    }

    private suspend fun reportShown(ref: String) {
        val answer = repository.reportAd(AndroidAdViewRequest(offer = ref, placement = placement, lessonOrder = lessonOrder))
        viewId = (answer as? ApiResult.Success)?.value?.viewId
    }

    /** The picture or the video did not come; the learner sees nothing, the owner's Inbox does. */
    fun onBroken() {
        failed(if (_state.value.offer != null) DiagSite.SHOP_SCENE else DiagSite.ADS_MEDIA)
        _state.update { it.copy(unavailable = true) }
    }

    /**
     * Reports what was seen and what the learner chose, and closes.
     *
     * The report is not a request for anything, so its outcome cannot keep
     * the learner on this screen: whether the server counted it or the call
     * never arrived, it is over either way.
     */
    fun onLeave(action: String? = null) {
        val current = _state.value
        val offer = current.offer
        if (current.isFinishing || offer == null && !current.canContinue) return
        // The learner is free at once; the report follows by itself.
        _state.update { it.copy(isFinishing = true, finished = true, error = null) }
        viewModelScope.launch {
            val seconds = current.elapsedSeconds
            if (offer == null) {
                repository.reportAd(AndroidAdViewRequest(
                    adId = adId, watchedSeconds = seconds, placement = placement, lessonOrder = lessonOrder,
                    action = action ?: opened))
            } else {
                shown?.join()
                if (viewId == null) reportShown(offer.ref)
                viewId?.let { repository.reportAd(AndroidAdViewRequest(
                    viewId = it, watchedSeconds = seconds, placement = placement, action = action)) }
            }
        }
    }

    private var opened: String? = null

    /** The ad's own address was opened; the ad itself stays until the learner closes it. */
    fun onLinkOpened() {
        opened = "link"
    }

    override fun onCleared() {
        ticker?.cancel()
        super.onCleared()
    }

    companion object {
        /** One block after a finished lesson. */
        const val PLACEMENT_LESSON_END = "lesson_end"
        private const val ASK_MILLIS = 8_000L
        private const val UNNAMED_REST_MILLIS = 60 * 60 * 1_000L
        private const val LONGEST_REST_MILLIS = 26 * 60 * 60 * 1_000L

        /** The modal in the centre of the screen, whatever section is open. */
        const val PLACEMENT_SCREEN_CENTER = "screen_center"
    }

    class Factory(
        private val repository: FeatureRepository,
        private val placement: String,
        private val lessonOrder: Int = 0,
        private val adsStarted: Boolean = true,
        private val settings: AppSettings,
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T = AdViewModel(
            repository, placement, lessonOrder, adsStarted,
            quietUntil = { settings.adQuietUntil(placement) },
            beQuietUntil = { settings.setAdQuietUntil(placement, it) },
            failed = { Diagnostics.report(Diagnostics.scope(), DiagFeature.COURSE_ADS, DiagFailure.LOAD_FAILED, it) },
        ) as T
    }
}
