package com.pomp.hskai.feature.feedback

import com.pomp.hskai.core.network.ApiResult
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.*
import org.junit.Assert.*
import retrofit2.Response

@OptIn(ExperimentalCoroutinesApi::class)
class ActivityFeedbackViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    @Before fun setup() = Dispatchers.setMain(dispatcher)
    @After fun teardown() = Dispatchers.resetMain()
    private val choices = FeedbackChoices(
        liked = listOf(FeedbackOption("practice","Practice"),FeedbackOption("other","Other")),
        liked_sub = mapOf("practice" to listOf(FeedbackOption("daily","Daily"))),
        disliked = listOf(FeedbackOption("limits","Limits"),FeedbackOption("unclear","Unclear")),
        disliked_detail_required = listOf("unclear"),
        paid = listOf(FeedbackOption("useful","Useful")),
        paid_sub_positive = listOf(FeedbackOption("lessons","Lessons"),FeedbackOption("other","Other")),
    )
    private class Fake(var prompt: ActivityFeedbackPrompt?): AndroidActivityFeedbackApi {
        var requests = 0
        val sent = mutableListOf<Map<String,String>>()
        val body get() = sent.lastOrNull()
        var topics = emptyList<String>()
        var failure: ((Int) -> Response<FeedbackSubmitReply>?)? = null
        val reply = CompletableDeferred<Response<FeedbackSubmitReply>>()
        override suspend fun prepareFeedback(auth: String, request: FeedbackPrepare): Response<FeedbackPrepareReply> {
            requests++; topics = request.topics; return Response.success(FeedbackPrepareReply(true,prompt))
        }
        override suspend fun submitFeedback(auth: String, request: Map<String,String>): Response<FeedbackSubmitReply> {
            sent += request; return failure?.invoke(sent.size) ?: reply.await()
        }
    }
    @Test fun canonicalFreeFlowCollectsOneQuestionAtATimeAndNeverWaitsForTheServer() = runTest(dispatcher) {
        val api=Fake(ActivityFeedbackPrompt(5,choices=choices))
        val vm=ActivityFeedbackViewModel(ActivityFeedbackRepository(api,{ ApiResult.Success("test") }))
        vm.prepare("practice","hsk1"); runCurrent()
        assertEquals("liked_code",vm.state.value.question?.key)
        vm.answer("practice"); assertEquals("liked_sub_code",vm.state.value.question?.key)
        vm.answer("daily"); assertEquals("disliked_code",vm.state.value.question?.key)
        vm.answer("limits"); runCurrent()
        assertTrue("the thanks do not wait", vm.state.value.completed)
        assertEquals("the reward does", 0, vm.delivered.value)
        assertEquals(mapOf("feedback_id" to "5","liked_code" to "practice","liked_sub_code" to "daily","disliked_code" to "limits"), api.body)
        vm.close()
        api.reply.complete(Response.success(FeedbackSubmitReply(true,true))); runCurrent()
        assertEquals(1, vm.delivered.value)
        assertEquals(1, api.sent.size)
        vm.prepare("practice","hsk1"); runCurrent(); assertEquals(1,api.requests)
    }
    @Test fun requiredDetailsAndBackNeverCarryStaleDependentAnswers() = runTest(dispatcher) {
        val api=Fake(ActivityFeedbackPrompt(6,choices=choices))
        val vm=ActivityFeedbackViewModel(ActivityFeedbackRepository(api,{ ApiResult.Success("test") }))
        vm.prepare("lesson","hsk1",1); runCurrent()
        vm.answer("other"); assertEquals("liked_other_text",vm.state.value.question?.key)
        vm.next(); assertEquals(1,vm.state.value.step)
        vm.answer("Detail"); vm.next(); vm.answer("unclear")
        assertEquals("disliked_detail_text",vm.state.value.question?.key)
        vm.back(); vm.answer("limits"); runCurrent()
        assertEquals("Detail",api.body?.get("liked_other_text"))
        assertFalse(api.body!!.containsKey("disliked_detail_text"))
        api.reply.complete(Response.success(FeedbackSubmitReply(true,true))); runCurrent()
    }
    @Test fun notNowUsesExistingTwentyFourHourRetryAcrossContexts() = runTest(dispatcher) {
        var now = 1000L
        val api = Fake(ActivityFeedbackPrompt(8,choices=choices,reward_hint="30 min Pro",dismiss_label="Not now"))
        val vm = ActivityFeedbackViewModel(ActivityFeedbackRepository(api,{ ApiResult.Success("test") }), { now })
        vm.prepare("practice","hsk1"); runCurrent()
        vm.close()
        now += 24*60*60*1000L - 1
        vm.prepare("voice","hsk1"); runCurrent()
        assertEquals(1,api.requests)
        now++
        vm.prepare("voice","hsk1"); runCurrent()
        assertEquals(2,api.requests)
    }
    @Test fun aLostAnswerIsSentAgainBehindTheScreenAndARefusedOneIsNot() = runTest(dispatcher) {
        fun failed(status: Int, code: String) = Response.error<FeedbackSubmitReply>(status,
            """{"ok":false,"error":"$code"}""".toResponseBody("application/json".toMediaType()))
        var lostForGood = 0
        suspend fun TestScope.answered(failure: (Int) -> Response<FeedbackSubmitReply>?): Pair<Fake, ActivityFeedbackViewModel> {
            val api = Fake(ActivityFeedbackPrompt(9, choices = choices)).also { it.failure = failure }
            val vm = ActivityFeedbackViewModel(ActivityFeedbackRepository(api, { ApiResult.Success("test") }), lost = { lostForGood++ })
            vm.prepare("practice", "hsk1"); runCurrent()
            vm.answer("other"); vm.answer("Detail"); vm.next(); vm.answer("limits"); vm.close()
            advanceUntilIdle()
            return api to vm
        }
        val (lost, vm) = answered { if (it < 3) failed(503, "unavailable") else Response.success(FeedbackSubmitReply(true, true)) }
        assertEquals(3, lost.sent.size)
        assertEquals("the same whole answer", 1, lost.sent.toSet().size)
        assertEquals(1, vm.delivered.value)
        val (refused, other) = answered { failed(409, "feedback_already_completed") }
        assertEquals(1, refused.sent.size)
        assertEquals(0, other.delivered.value)
        assertEquals("neither is a failure to tell the owner about", 0, lostForGood)
        val (never, _) = answered { failed(503, "unavailable") }
        assertEquals(5, never.sent.size)
        assertEquals("told once, after the last attempt", 1, lostForGood)
    }
    @Test fun lentaIsAskedAboutWithItsOwnWordsAsSoonAsEnoughWasWatched() = runTest(dispatcher) {
        val api = Fake(null)
        val vm = ActivityFeedbackViewModel(ActivityFeedbackRepository(api, { ApiResult.Success("test") }))
        vm.prepare("stories", "hsk1"); runCurrent()
        assertEquals(listOf("stories"), api.topics)
        assertNull(vm.state.value.prompt)
        api.prompt = ActivityFeedbackPrompt(10, choices = FeedbackChoices(liked = listOf(FeedbackOption("story", "Story")),
            disliked = listOf(FeedbackOption("fast", "Fast"))), questions = FeedbackOwnQuestions("Good?", "Bad?"))
        vm.prepare("stories", "hsk1"); runCurrent()  // the same visit a part later, not a day later
        assertEquals("Good?", vm.state.value.prompt?.questions?.liked)
        vm.answer("story"); vm.answer("fast"); runCurrent()
        assertEquals(mapOf("feedback_id" to "10", "liked_code" to "story", "disliked_code" to "fast"), api.body)
        vm.close(); vm.prepare("stories", "hsk1"); runCurrent()
        assertEquals("one question a day", 2, api.requests)
    }
    @Test fun paidQuestionsDoNotAskTheFreeQuestionnaire() {
        val prompt=ActivityFeedbackPrompt(7,paid=true,choices=choices)
        assertEquals(listOf("paid_code"),feedbackQuestions(prompt,emptyMap()).map { it.key })
        assertEquals(listOf("paid_code","paid_sub_code","paid_other_text"),
            feedbackQuestions(prompt,mapOf("paid_code" to "useful","paid_sub_code" to "other")).map { it.key })
    }
}
