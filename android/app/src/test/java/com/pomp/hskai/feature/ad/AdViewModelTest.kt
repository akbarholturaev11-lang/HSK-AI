package com.pomp.hskai.feature.ad

import androidx.lifecycle.viewModelScope
import com.pomp.hskai.core.diagnostics.DiagSite
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.api.AndroidAdDto
import com.pomp.hskai.data.api.AndroidAdListResponse
import com.pomp.hskai.data.api.AndroidAdViewRequest
import com.pomp.hskai.data.api.AndroidAdViewResponse
import com.pomp.hskai.data.api.AndroidFeatureApi
import com.pomp.hskai.data.api.SHOP_SCENE_FORMAT
import com.pomp.hskai.data.api.ShopLayerDto
import com.pomp.hskai.data.api.ShopOfferDto
import com.pomp.hskai.data.api.ShopSceneDto
import com.pomp.hskai.data.repository.FeatureRepository
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.cancel
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import retrofit2.Response
import java.lang.reflect.Proxy
import java.time.Instant
import kotlin.coroutines.Continuation
import kotlin.coroutines.intrinsics.startCoroutineUninterceptedOrReturn

/** The phone asks once, shows what came, and is quiet until the moment the server named. */
@OptIn(ExperimentalCoroutinesApi::class)
class AdViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    @Before fun setup() = Dispatchers.setMain(dispatcher)
    @After fun cleanup() = Dispatchers.resetMain()

    private val models = mutableListOf<AdViewModel>()

    /** A counting screen never ends by itself, so a failed check must stop it or the run waits for ever. */
    private fun check(body: suspend TestScope.() -> Unit) = runTest(dispatcher) {
        try { body() } finally { models.forEach { it.viewModelScope.cancel() } }
    }

    private val picture = AndroidAdDto(id = 7, mediaType = "photo", mediaUrl = "/uploads/course_ads/a.webp", skipAfterSeconds = 5)
    private val offer = ShopOfferDto(ref = "laklak:p1", linkUrl = "https://shop.example/p/p1",
        scene = ShopSceneDto(id = "s", format = SHOP_SCENE_FORMAT, layers = listOf(ShopLayerDto(kind = "image"))))

    private inner class Phone(
        private val answer: AndroidAdListResponse?,
        private val started: Boolean = true,
        var quiet: Long = 0L,
        private val view: CompletableDeferred<Unit> = CompletableDeferred(Unit),
        private val line: CompletableDeferred<Unit> = CompletableDeferred(Unit),
    ) {
        var asked = 0
        var offers: Int? = null
        val reports = mutableListOf<AndroidAdViewRequest>()
        val failures = mutableListOf<DiagSite>()

        @Suppress("UNCHECKED_CAST")
        private val api = Proxy.newProxyInstance(AndroidFeatureApi::class.java.classLoader, arrayOf(AndroidFeatureApi::class.java)) { _, method, args ->
            when (method.name) {
                "ads" -> {
                    asked++
                    offers = args!!.filterIsInstance<Int>().lastOrNull { it == SHOP_SCENE_FORMAT }
                    (suspend {
                        line.await()
                        if (answer == null) Response.error(503, "{}".toResponseBody()) else Response.success(answer)
                    }).startCoroutineUninterceptedOrReturn(args.last() as Continuation<Response<AndroidAdListResponse>>)
                }
                "adView" -> {
                    reports += args!!.filterIsInstance<AndroidAdViewRequest>().single()
                    (suspend { view.await(); Response.success(AndroidAdViewResponse(ok = true, viewId = 41)) })
                        .startCoroutineUninterceptedOrReturn(args.last() as Continuation<Response<AndroidAdViewResponse>>)
                }
                else -> error("An ad must not call ${method.name}")
            }
        } as AndroidFeatureApi

        fun open(placement: String = AdViewModel.PLACEMENT_LESSON_END) = AdViewModel(
            FeatureRepository(api, { ApiResult.Success("token") }), placement, lessonOrder = 3, adsStarted = started,
            quietUntil = { quiet }, beQuietUntil = { quiet = it }, now = { NOW }, failed = { failures += it }).also(models::add)
    }

    @Test fun `a product is reported when it is seen and again with what the learner chose`() = check {
        val phone = Phone(AndroidAdListResponse(ok = true, offer = offer, ads = listOf(picture)))
        val model = phone.open(); runCurrent()
        assertEquals(SHOP_SCENE_FORMAT, phone.offers)
        assertEquals(offer, model.state.value.offer)
        assertNull("the ordinary ad waits for its own turn", model.state.value.ad)
        assertTrue("nothing is counted before it is seen", phone.reports.isEmpty())
        model.onShown(); advanceTimeBy(3_100)
        model.onLeave("practice")
        assertTrue("the screen closes in the same moment", model.state.value.finished)
        runCurrent()
        assertEquals(listOf("laklak:p1", null), phone.reports.map { it.offer })
        assertEquals(listOf(null, 41), phone.reports.map { it.viewId })
        assertEquals("practice", phone.reports.last().action)
        assertEquals(3, phone.reports.last().watchedSeconds)
    }

    @Test fun `the cross works at once even while the first report is still on its way`() = check {
        val slow = CompletableDeferred<Unit>()
        val phone = Phone(AndroidAdListResponse(ok = true, offer = offer), view = slow)
        val model = phone.open(); runCurrent()
        model.onShown(); runCurrent()
        model.onLeave()
        assertTrue(model.state.value.finished)
        assertEquals(1, phone.reports.size)
        slow.complete(Unit); runCurrent()
        assertEquals(41, phone.reports.last().viewId)
        model.onLeave("link"); runCurrent()
        assertEquals("one leaving, one report", 2, phone.reports.size)
    }

    @Test fun `a scene this build cannot draw is passed over`() = check {
        val newer = offer.copy(scene = offer.scene.copy(format = SHOP_SCENE_FORMAT + 1))
        val model = Phone(AndroidAdListResponse(ok = true, offer = newer, ads = listOf(picture))).open(); runCurrent()
        assertNull(model.state.value.offer)
        assertEquals(7, model.state.value.ad?.id)
    }

    @Test fun `before the first limit only a product may come`() = check {
        val plain = Phone(AndroidAdListResponse(ok = true, ads = listOf(picture)), started = false).open(); runCurrent()
        assertTrue(plain.state.value.unavailable)
        val advised = Phone(AndroidAdListResponse(ok = true, offer = offer), started = false).open(); runCurrent()
        assertEquals(offer, advised.state.value.offer)
    }

    @Test fun `the phone does not ask again before the moment the server named`() = check {
        val later = Instant.ofEpochMilli(NOW + 5 * HOUR).toString()
        val phone = Phone(AndroidAdListResponse(ok = true, againAt = later))
        assertTrue(phone.open().let { runCurrent(); it.state.value.unavailable })
        assertEquals(NOW + 5 * HOUR, phone.quiet)
        phone.open(); runCurrent()
        assertEquals("the second opening costs the server nothing", 1, phone.asked)
        val far = Phone(AndroidAdListResponse(ok = true, againAt = Instant.ofEpochMilli(NOW + 900 * HOUR).toString()))
        far.open(); runCurrent()
        assertEquals("a wrong clock cannot silence it for weeks", NOW + 26 * HOUR, far.quiet)
    }

    @Test fun `a failed request does not silence the next one`() = check {
        val phone = Phone(null)
        assertTrue(phone.open().let { runCurrent(); it.state.value.unavailable })
        assertEquals(0L, phone.quiet)
    }

    @Test fun `a slow line lets the course go on after eight seconds`() = check {
        val phone = Phone(AndroidAdListResponse(ok = true, offer = offer), line = CompletableDeferred())
        val model = phone.open(); advanceTimeBy(7_900)
        assertTrue(model.state.value.isLoading)
        advanceTimeBy(200)
        assertTrue(model.state.value.unavailable)
        assertEquals(0L, phone.quiet)
    }

    @Test fun `a picture that did not come is told to the owner and closes silently`() = check {
        val phone = Phone(AndroidAdListResponse(ok = true, offer = offer))
        val model = phone.open(); runCurrent(); model.onBroken(); runCurrent()
        assertTrue(model.state.value.unavailable)
        assertEquals(listOf(DiagSite.SHOP_SCENE), phone.failures)
        assertTrue("what nobody saw is not a view", phone.reports.isEmpty())
        val film = Phone(AndroidAdListResponse(ok = true, ads = listOf(picture)))
        film.open().let { runCurrent(); it.onBroken() }
        assertEquals(listOf(DiagSite.ADS_MEDIA), film.failures)
    }

    @Test fun `an ordinary ad keeps its seconds and tells of an opened link`() = check {
        val phone = Phone(AndroidAdListResponse(ok = true, ads = listOf(picture)))
        val model = phone.open(); runCurrent(); model.onShown(); advanceTimeBy(4_100)
        model.onLeave()
        assertFalse("its five seconds are not over", model.state.value.finished)
        advanceTimeBy(1_100); model.onLinkOpened(); model.onLeave(); runCurrent()
        assertTrue(model.state.value.finished)
        assertEquals(7 to "link", phone.reports.single().let { it.adId to it.action })
    }

    private companion object {
        const val NOW = 1_800_000_000_000L
        const val HOUR = 3_600_000L
    }
}
