package com.pomp.hskai.feature.subscription

import com.pomp.hskai.core.network.ApiResult
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import kotlinx.serialization.json.Json
import org.junit.*
import org.junit.Assert.*
import retrofit2.Response

@OptIn(ExperimentalCoroutinesApi::class)
class LavaCheckoutViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    @Before fun setup() = Dispatchers.setMain(dispatcher)
    @After fun teardown() = Dispatchers.resetMain()
    private class Fake : AndroidLavaApi {
        val plans = listOf(LavaPlan("1_month", 1, 30, "10.00", "USD"), LavaPlan("12_months", 12, 365, "90.00", "USD"))
        var overview = LavaOverview(true, LavaBlock(mode = "both", plans = plans))
        var startReply = CompletableDeferred<Response<LavaReply>>()
        var statusReply = LavaReply(ok = true, checkout_id = 7, status = "pending")
        val perInvoiceStatus = mutableMapOf<Int, LavaReply>()
        var deferredStatus: CompletableDeferred<Response<LavaReply>>? = null
        var offer = ExitReply(true, true, false, 20, "2026-11-12T00:00:00Z")
        var starts = 0
        var overviewReads = 0
        val overviewContexts = mutableListOf<LavaContext>()
        var overviewFailure = false
        var refreshRefusal: Pair<Int, String>? = null
        var lastStart: LavaStart? = null
        var checks = 0
        var claims = 0
        var cancels = 0
        var lastExit: ExitAction? = null
        override suspend fun providerOverview(auth: String, body: LavaContext): Response<LavaOverview> {
            overviewReads++
            overviewContexts += body
            if (body.provider_entry_id != null) refreshRefusal?.let { (status, payload) ->
                return Response.error(status, payload.toResponseBody("application/json".toMediaType()))
            }
            return if (overviewFailure) Response.error(503, "{}".toResponseBody()) else Response.success(overview)
        }
        override suspend fun start(auth: String, body: LavaStart): Response<LavaReply> { starts++; lastStart = body; return startReply.await() }
        override suspend fun status(auth: String, body: LavaId): Response<LavaReply> { checks++; return deferredStatus?.await() ?: Response.success(perInvoiceStatus[body.checkout_id] ?: statusReply) }
        override suspend fun cancel(auth: String, body: Map<String, String>): Response<LavaReply> {
            cancels++; return Response.success(LavaReply(ok = true))
        }
        override suspend fun exitOffer(auth: String, body: ExitAction): Response<ExitReply> {
            lastExit = body
            if (body.action == "claim") claims++
            return Response.success(offer)
        }
        fun model(telemetry: ProCheckoutTelemetry? = null) = LavaCheckoutViewModel(LavaCheckoutRepository(this, { ApiResult.Success("token") }), "tj", telemetry = telemetry)
    }
    @Test fun uiStagesAndInvoiceAttributionStayOnTheOpeningBearer() = runTest(dispatcher) {
        for ((sameOwner, supported) in listOf(true to true, false to true, true to false)) {
            val events = mutableListOf<String>()
            val telemetry = object : ProCheckoutTelemetry {
                override val attemptId = "native-attempt"
                override val source = "course_limit"
                override fun ownsSession(token: String) = sameOwner && token == "token"
                override fun record(event: String, plan: String?, method: String?) { events += event }
            }
            val fake = Fake()
            fake.overview = fake.overview.copy(pro_analytics_version = if (supported) 1 else 0)
            fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/verified")))
            val vm = fake.model(telemetry); runCurrent()
            assertTrue(events.isEmpty()) // loading/default selection is not a user choice
            vm.chooseProviderPlan("12_months"); vm.email("learner@example.com"); vm.start(); runCurrent()
            assertEquals(listOf("plan_selected"), events)
            assertEquals(if (sameOwner && supported) "native-attempt" else null, fake.lastStart?.attempt_id)
            assertEquals(if (sameOwner && supported) "course_limit" else null, fake.lastStart?.ui_source)
            fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
            vm.urlOpened(true); vm.refresh(); runCurrent()
            assertFalse(events.any { it in setOf("checkout_started", "checkout_paid") })
        }
    }

    @Test fun startsWithTheServerPrefilledEmailWithoutTyping() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(email = "learner@example.com"))
        fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/verified")))
        val vm = fake.model()
        runCurrent()
        vm.start()
        runCurrent()
        assertEquals("learner@example.com", fake.lastStart?.email)
        assertEquals(1, fake.starts)
    }

    @Test fun duplicateStartAndBrowserReturnNeverGrantAccess() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.email("a@b.co"); vm.start(); vm.start(); runCurrent()
        assertEquals(1, fake.starts)
        fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/verified")))
        runCurrent()
        assertEquals("pending", vm.state.value.status)
        vm.urlOpened(true); vm.refresh(); runCurrent()
        assertEquals("pending", vm.state.value.status)
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
        vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        vm.start(); runCurrent(); assertEquals(1, fake.starts)
    }
    @Test fun lostStartReplyRequiresCanonicalPendingReadBeforeAnotherStart() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.email("a@b.co"); vm.start(); runCurrent()
        fake.startReply.complete(Response.error(503, "{}".toResponseBody())); runCurrent()
        assertTrue(vm.state.value.uncertainStart)
        vm.start(); runCurrent(); assertEquals(1, fake.starts)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 9))
        vm.load(); runCurrent()
        assertEquals(9, vm.state.value.checkoutId)
        vm.start(); runCurrent(); assertEquals(1, fake.starts)
    }
    @Test fun browserReturnChecksTheSameInvoiceAndPendingStaysVisible() = runTest(dispatcher) {
        for (status in listOf("pending", "paid", "cancelled", "failed", "expired")) {
            val fake = Fake()
            val events = mutableListOf<String>()
            val telemetry = object : ProCheckoutTelemetry {
                override val attemptId = "browser-return-attempt"
                override val source = "course_limit"
                override fun record(event: String, plan: String?, method: String?) { events += event }
            }
            fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 7))
            val vm = fake.model(telemetry); runCurrent()
            fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = null))
            fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = status)
            vm.browserReturned(); runCurrent()
            assertEquals(status, status == "paid", vm.state.value.closeRequested)
            assertEquals(status, if (status == "pending" || status == "paid") 7 else 0, vm.state.value.checkoutId)
            assertEquals(1, fake.checks)
            assertEquals(0, fake.starts)
            assertEquals(if (status in setOf("failed", "cancelled", "expired")) listOf("checkout_failed") else emptyList<String>(), events)
        }
    }
    @Test fun browserReturnJoinsAnExistingStatusReadAndUnknownResultsStayRecoverable() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 7))
        fake.deferredStatus = CompletableDeferred()
        val vm = fake.model(); runCurrent()
        vm.refresh(); runCurrent()
        vm.browserReturned(); runCurrent()
        assertEquals(1, fake.checks)
        fake.deferredStatus!!.complete(Response.success(LavaReply(ok = false, status = "paid")))
        runCurrent()
        assertFalse(vm.state.value.closeRequested)
        assertEquals("pending", vm.state.value.status)
        assertFalse(vm.state.value.busy)
        assertTrue(vm.state.value.error)
        fake.deferredStatus = null
        vm.refresh(); runCurrent()
        assertFalse(vm.state.value.closeRequested)
        assertEquals("pending", vm.state.value.status)
        assertEquals(0, fake.starts)
    }
    @Test fun serverBlockedAndUnpricedPlansCannotStart() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = LavaBlock(mode = "lava_only", plans = listOf(LavaPlan("12_months",12)), blocked_reason = "checkout_needs_review"))
        val vm = fake.model(); runCurrent(); vm.email("a@b.co"); vm.chooseProviderPlan("1_month"); vm.start(); runCurrent()
        assertEquals(0, fake.starts)
        assertEquals("", vm.state.value.plan)
    }
    @Test fun unacceptedClaimCannotChangeCheckoutMode() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.requestProviderClose(); runCurrent(); assertNotNull(vm.state.value.offer)
        vm.claim(); runCurrent()
        assertEquals("subscription", vm.state.value.mode)
        assertTrue(vm.state.value.error)
        fake.offer = fake.offer.copy(accepted = true)
        vm.claim(); runCurrent()
        assertEquals("exit_discount", vm.state.value.mode)
        assertNull(vm.state.value.offer)
    }
    @Test fun missingPromoClosesWithoutInventedOffer() = runTest(dispatcher) {
        val fake = Fake(); fake.offer = ExitReply(ok = true)
        val vm = fake.model(); runCurrent(); vm.requestProviderClose(); runCurrent()
        assertTrue(vm.state.value.closeRequested)
        assertNull(vm.state.value.offer)
    }
    @Test fun retiredExitPromoDoesNotSilentlyBecomeFullPrice() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.requestProviderClose(); runCurrent()
        fake.offer = fake.offer.copy(accepted = true)
        fake.overview = LavaOverview(ok = true)
        vm.claim(); runCurrent()
        assertEquals("exit_discount", vm.state.value.mode)
        assertTrue(vm.state.value.error)
        assertNull(vm.state.value.block)
        vm.start(); runCurrent(); assertEquals(0, fake.starts)
    }
    @Test fun regionChangeUsesServerPriceWithoutReloadAndPassesInvoiceCurrency() = runTest(dispatcher) {
        val fake = Fake()
        val rub = fake.plans.map { it.copy(currency = "RUB", amount = "900.00") }
        fake.overview = LavaOverview(true, LavaBlock(mode = "both", plans = fake.plans,
            currency = "USD", plans_by_currency = mapOf("USD" to fake.plans, "RUB" to rub)))
        val vm = fake.model(); runCurrent()
        assertEquals("USD", vm.state.value.currency)
        vm.chooseRegion("ru"); runCurrent()
        assertEquals("RUB", vm.state.value.currency)
        assertEquals("900.00", vm.state.value.visiblePlans.first().amount)
        assertEquals(1, fake.overviewReads)
        assertTrue(fake.overview.lava!!.prefersManual("tj"))
        assertTrue(fake.overview.lava!!.prefersManual("cn"))
        assertFalse(fake.overview.lava!!.prefersManual("ru"))
        vm.email("a@b.co"); vm.start(); runCurrent()
        assertEquals("RUB", fake.lastStart?.currency)
        fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/verified")))
        runCurrent()
        vm.chooseRegion("uz"); runCurrent()
        assertEquals("RUB", vm.state.value.currency)
        assertEquals(1, fake.overviewReads)
    }
    @Test fun onlyAcknowledgedProviderOpeningCanBePassedToManualCheckout() = runTest(dispatcher) {
        val fake = Fake()
        val vm = fake.model(); runCurrent()
        assertNull(vm.state.value.providerEntryId)
        fake.overview = fake.overview.copy(provider_entry_id = 42)
        vm.load(); runCurrent()
        assertEquals(42, vm.state.value.providerEntryId)
        vm.chooseRegion("cn"); runCurrent()
        assertEquals(42, vm.state.value.providerEntryId)
        assertEquals(2, fake.overviewReads)
        assertEquals(listOf(null, null), fake.overviewContexts.map { it.provider_entry_id })
        vm.load(); runCurrent()
        // Legacy server issued an entry for manual fallback, not for overview POST reuse.
        assertNull(fake.overviewContexts.last().provider_entry_id)
        assertEquals(42, vm.state.value.providerEntryId)
        fake.overview = fake.overview.copy(supports_provider_entry_refresh = true)
        vm.load(); runCurrent()
        assertNull(fake.overviewContexts.last().provider_entry_id)
        vm.load(); runCurrent()
        assertEquals(42, fake.overviewContexts.last().provider_entry_id)
        val fresh = fake.model(); runCurrent()
        assertNull(fake.overviewContexts.last().provider_entry_id)
        assertEquals(42, fresh.state.value.providerEntryId)
    }
    @Test fun manualPendingCanRecoverWithoutOverridingProviderRecovery() {
        val pending = NativeLavaState(loading = false, block = LavaBlock(mode = "both", blocked_reason = "payment_pending"))
        assertTrue(pending.hasManualPending())
        assertTrue(pending.copy(block = pending.block!!.copy(mode = "lava_only")).hasManualPending())
        assertFalse(pending.copy(checkoutId = 7).hasManualPending())
        assertFalse(pending.copy(uncertainStart = true).hasManualPending())
        assertFalse(pending.copy(block = pending.block!!.copy(pending_checkout_id = 7)).hasManualPending())
        assertFalse(pending.copy(block = pending.block!!.copy(blocked_reason = "chargeback_open")).hasManualPending())
    }
    @Test fun providerUrlsAreHttpsAndExactHostOnly() {
        assertNotNull(safeLavaPaymentUrl("https://pay.lava.top/123"))
        listOf("http://pay.lava.top/a", "https://pay.lava.top.evil.example/a", "https://evil@pay.lava.top/a",
            "https://pay.lava.top:8443/a", "javascript:alert(1)", "https://example.com").forEach { assertNull(it, safeLavaPaymentUrl(it)) }
    }
    @Test fun delayedWebhookRefreshUpdatesSameInvoiceWithoutAnotherStart() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.email("a@b.co"); vm.start(); runCurrent()
        fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/verified")))
        runCurrent(); vm.urlOpened(true)
        repeat(3) { vm.refresh(); runCurrent(); assertEquals("pending", vm.state.value.status) }
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
        vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        assertEquals(1, fake.starts)
        assertEquals(4, fake.checks)
    }
    @Test fun unacknowledgedPaidResponseCannotGrantPro() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        fake.statusReply = LavaReply(ok = false, status = "paid")
        vm.refresh(); runCurrent()
        assertEquals("pending", vm.state.value.status)
        assertTrue(vm.state.value.error)
        assertEquals(0, fake.starts)
    }
    @Test fun verifiedFailureReturnsToCanonicalPlansAndRetriesWithinTheSameAttempt() = runTest(dispatcher) {
        for (status in listOf("failed", "cancelled", "expired")) {
            val events = mutableListOf<String>()
            val telemetry = object : ProCheckoutTelemetry {
                override val attemptId = "opening-attempt"
                override val source = "course_limit"
                override fun ownsSession(token: String) = token == "token"
                override fun record(event: String, plan: String?, method: String?) { events += event }
            }
            val fake = Fake()
            fake.overview = fake.overview.copy(pro_analytics_version = 1)
            fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/old")))
            val vm = fake.model(telemetry); runCurrent()
            vm.chooseProviderPlan("12_months"); vm.email("learner@example.com"); vm.start(); runCurrent()
            fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = status)
            vm.refresh(); runCurrent()
            assertEquals(2, fake.overviewReads)
            assertEquals(1, fake.starts)
            assertEquals(0, vm.state.value.checkoutId)
            assertEquals("", vm.state.value.status)
            assertNull(vm.state.value.paymentUrl)
            assertNull(vm.state.value.launchUrl)
            assertTrue(vm.state.value.paymentFailed)
            assertFalse(vm.state.value.uncertainStart)
            assertEquals("12_months", vm.state.value.plan)
            assertEquals("learner@example.com", vm.state.value.email)
            vm.refresh(); runCurrent()
            assertEquals(1, fake.checks)
            assertEquals(1, events.count { it == "checkout_failed" })
            fake.startReply = CompletableDeferred(Response.success(LavaReply(true, 8, "https://pay.lava.top/new")))
            vm.start(); vm.start(); runCurrent()
            assertEquals(2, fake.starts)
            assertEquals(8, vm.state.value.checkoutId)
            assertEquals("opening-attempt", fake.lastStart?.attempt_id)
            assertFalse(vm.state.value.paymentFailed)
        }
    }
    @Test fun failedPaymentRequiresAnAcknowledgedOverviewBeforeAnotherStart() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.email("a@b.co"); vm.start(); runCurrent()
        fake.startReply.complete(Response.success(LavaReply(true, 7, "https://pay.lava.top/old"))); runCurrent()
        fake.overviewFailure = true
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "failed")
        vm.refresh(); runCurrent(); vm.start(); runCurrent()
        assertTrue(vm.state.value.uncertainStart)
        assertTrue(vm.state.value.error)
        assertEquals(1, fake.starts)
        fake.overviewFailure = false
        fake.overview = fake.overview.copy(ok = false)
        vm.load(); runCurrent(); vm.start(); runCurrent()
        assertTrue(vm.state.value.uncertainStart)
        assertEquals(1, fake.starts)
        fake.overview = fake.overview.copy(ok = true)
        vm.load(); runCurrent()
        assertFalse(vm.state.value.uncertainStart)
        assertEquals(1, fake.starts)
    }
    @Test fun unacknowledgedFailureCannotDiscardPendingAndPaidCannotBeDowngraded() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        for (reply in listOf(
            LavaReply(ok = false, checkout_id = 7, status = "failed"),
            LavaReply(ok = true, checkout_id = 7, status = "unknown"),
            LavaReply(ok = true, status = "paid"), // missing identity
            LavaReply(ok = true, checkout_id = 8, status = "paid"), // another invoice
        )) {
            fake.statusReply = reply; vm.refresh(); runCurrent()
            assertEquals(7, vm.state.value.checkoutId)
            assertEquals("pending", vm.state.value.status)
            assertFalse(vm.state.value.paymentFailed)
            assertEquals(1, fake.overviewReads)
        }
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid"); vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "failed"); vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        assertFalse(vm.state.value.paymentFailed)
        assertEquals(5, fake.checks) // no sixth network read once this invoice is verified paid
    }
    @Test fun offerBackPreservesCheckoutAndFirstStepXExits() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.chooseProviderPlan("12_months"); vm.email("a@b.co")
        vm.requestProviderClose(); runCurrent(); assertNotNull(vm.state.value.offer)
        vm.dismissOffer()
        assertFalse(vm.state.value.closeRequested)
        assertNull(vm.state.value.offer)
        assertEquals("12_months", vm.state.value.plan)
        assertEquals("a@b.co", vm.state.value.email)
        vm.requestProviderClose(); runCurrent()
        assertTrue(vm.state.value.closeRequested)
        assertEquals(0, fake.claims)
    }
    @Test fun explicitOfferDeclineClosesWithoutClaimOrPayment() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        vm.requestProviderClose(); runCurrent(); vm.declineOffer()
        assertTrue(vm.state.value.closeRequested)
        assertNull(vm.state.value.offer)
        assertEquals(0, fake.claims)
        assertEquals(0, fake.starts)
    }
    @Test fun offerFromTheLimitSheetHasNoPlansBehindItAndClaimLoadsTheDiscount() = runTest(dispatcher) {
        val fake = Fake()
        fun left() = LavaCheckoutViewModel(LavaCheckoutRepository(fake, { ApiResult.Success("token") }, origin = "course_limit"),
            "uz", exitOffer = fake.offer)
        val back = left(); runCurrent()
        assertEquals(0, fake.overviewReads)
        back.dismissOffer()
        assertTrue(back.state.value.closeRequested)

        val taken = left(); runCurrent()
        fake.offer = fake.offer.copy(accepted = true)
        taken.claim(); runCurrent()
        assertEquals("exit_discount", taken.state.value.mode)
        assertEquals(1, fake.overviewReads)
        assertEquals("course_limit", fake.lastExit?.source)
        taken.requestProviderClose(); runCurrent()
        assertTrue(taken.state.value.closeRequested) // the offer is asked once
    }
    @Test fun emailValidationBlocksInvalidInvoiceBeforeSending() = runTest(dispatcher) {
        val fake = Fake(); val vm = fake.model(); runCurrent()
        listOf("", "a@", "a b@c.co", "a@b", "a@b.co\nno").forEach {
            vm.email(it); vm.start(); runCurrent()
        }
        assertEquals(0, fake.starts)
        assertTrue(validCheckoutEmail(" learner@example.com "))
    }

    @Test fun pendingWaitEndsAt120SecondsWithoutCreatingOrFailingInvoice() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        advanceTimeBy(119_999); runCurrent()
        assertFalse(vm.state.value.waitTimedOut)
        advanceTimeBy(1); runCurrent()
        assertTrue(vm.state.value.waitTimedOut)
        assertEquals("pending", vm.state.value.status)
        assertEquals(7, vm.state.value.checkoutId)
        assertFalse(vm.state.value.paymentFailed)
        vm.chooseOtherPlans()
        vm.requestNewPayment(); vm.requestNewPayment(); runCurrent()
        assertTrue(vm.state.value.choosingPlans)
        assertTrue(vm.state.value.previousPaymentNotice)
        assertEquals(1, fake.checks)
        vm.confirmNewPayment(7); vm.start(); runCurrent()
        assertEquals(0, fake.starts)
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
        vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        assertEquals(0, fake.starts)
    }

    @Test fun explicitRecoveryConfirmationIsInvoiceBoundAndDoubleTapCreatesOnlyOneSuccessor() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = 7, recovery_allowed = true, email = "learner@example.com"))
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "pending", recovery_allowed = true)
        fake.startReply.complete(Response.success(LavaReply(ok = true, checkout_id = 8, payment_url = "https://pay.lava.top/new")))
        val vm = fake.model(); runCurrent()
        assertTrue(vm.state.value.waitTimedOut)
        vm.chooseOtherPlans()
        vm.requestNewPayment(); runCurrent()
        vm.dismissNewPayment()
        vm.confirmNewPayment(7); runCurrent()
        assertEquals(0, fake.starts)
        vm.requestNewPayment(); runCurrent()
        vm.chooseProviderPlan("12_months")
        vm.confirmNewPayment(9); runCurrent()
        assertEquals(0, fake.starts)
        vm.confirmNewPayment(7); vm.confirmNewPayment(7); runCurrent()
        assertEquals(1, fake.starts)
        assertEquals("12_months", fake.lastStart?.plan_type)
        assertEquals(7, fake.lastStart?.recovery_checkout_id)
        assertEquals(true, fake.lastStart?.confirm_new_payment)
        assertEquals(8, vm.state.value.checkoutId)
        assertEquals(7, vm.state.value.previousCheckoutId)
        assertFalse(vm.state.value.waitTimedOut)
        fake.perInvoiceStatus[7] = LavaReply(ok = true, checkout_id = 7, status = "paid")
        fake.perInvoiceStatus[8] = LavaReply(ok = true, checkout_id = 8, status = "pending")
        vm.refresh(); runCurrent()
        assertEquals(7, vm.state.value.checkoutId)
        assertEquals("paid", vm.state.value.status)
        assertEquals(1, fake.starts)
    }

    @Test fun recoveryAlreadyPaidAndUnknownResponseNeverCreatesAnotherPayment() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = 7, recovery_allowed = true, email = "learner@example.com"))
        val vm = fake.model(); runCurrent()
        fake.statusReply = LavaReply(ok = true, checkout_id = 99, status = "paid", recovery_allowed = true)
        vm.requestNewPayment(); runCurrent()
        assertEquals("pending", vm.state.value.status)
        assertFalse(vm.state.value.recoveryAllowed)
        vm.confirmNewPayment(7); runCurrent()
        assertEquals(0, fake.starts)
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
        vm.refresh(); runCurrent()
        assertEquals("paid", vm.state.value.status)
        assertEquals(0, fake.starts)
    }

    @Test fun accountChangedDuringStatusDiscardsLateReplyAndNeverStartsForNewAccount() = runTest(dispatcher) {
        val fake = Fake()
        var generation = 1L
        val repo = LavaCheckoutRepository(fake, { ApiResult.Success("token") },
            sessionProof = { ApiResult.Success("token-$generation" to generation) },
            sessionCurrent = { it == generation })
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = 7, recovery_allowed = true, email = "learner@example.com"))
        val vm = LavaCheckoutViewModel(repo, "uz"); runCurrent()
        fake.deferredStatus = CompletableDeferred()
        vm.requestNewPayment(); runCurrent()
        generation++
        fake.deferredStatus!!.complete(Response.success(LavaReply(ok = true, checkout_id = 7, status = "paid", recovery_allowed = true)))
        runCurrent()
        assertEquals("pending", vm.state.value.status)
        assertFalse(vm.state.value.recoveryAllowed)
        vm.confirmNewPayment(7); runCurrent()
        assertEquals(0, fake.starts)
    }

    @Test fun latePaidDuringRecoveryStartRefusalIsReconciledWithoutAnotherStart() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = 7, recovery_allowed = true, email = "learner@example.com"))
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "pending", recovery_allowed = true)
        val vm = fake.model(); runCurrent()
        vm.requestNewPayment(); runCurrent()
        vm.confirmNewPayment(7); runCurrent()
        assertEquals(1, fake.starts)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = null, recovery_allowed = false))
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "paid")
        fake.startReply.complete(Response.error(409, """{"error":"subscription_active"}""".toResponseBody()))
        runCurrent()
        assertEquals("paid", vm.state.value.status)
        assertEquals(7, vm.state.value.checkoutId)
        assertEquals(1, fake.starts)
    }

    @Test fun multipleActiveRecurringSubscriptionsNeverUseAmbiguousCancellation() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 2)))
        val vm = fake.model(); runCurrent()
        vm.cancelRenewal(); runCurrent()
        assertEquals(0, fake.cancels)
        assertEquals(2, vm.state.value.block?.subscription?.active_count)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 1)))
        vm.load(); runCurrent()
        vm.cancelRenewal(); runCurrent()
        assertEquals(1, fake.cancels)
    }

    @Test fun resumeKnownUrlRequiresCurrentAccountAndPendingStatus() = runTest(dispatcher) {
        val fake = Fake()
        var generation = 1L
        val repo = LavaCheckoutRepository(fake, { ApiResult.Success("token") },
            sessionProof = { ApiResult.Success("token-$generation" to generation) },
            sessionCurrent = { it == generation })
        fake.startReply.complete(Response.success(LavaReply(ok = true, checkout_id = 7,
            payment_url = "https://pay.lava.top/existing")))
        val vm = LavaCheckoutViewModel(repo, "uz"); runCurrent()
        vm.email("learner@example.com"); vm.start(); runCurrent()
        vm.urlOpened(true)
        vm.resumeExisting(); runCurrent()
        assertEquals("https://pay.lava.top/existing", vm.state.value.launchUrl)
        vm.urlOpened(true)
        generation++
        vm.resumeExisting(); runCurrent()
        assertNull(vm.state.value.launchUrl)
        assertFalse(repo.canLaunchForOpeningSession())
        assertEquals(1, fake.starts)
    }

    @Test fun freshOwnerUsesVerifiedActiveManagementForEitherLinkedPendingOrdering() = runTest(dispatcher) {
        for (pendingId in listOf(7, 8)) { // older pending/new paid and older paid/new pending
            val fake = Fake()
            fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
                subscription = LavaSubscription("active", true, "2027-03-01T00:00:00Z", 1, 1),
                email = "learner@example.com", pending_checkout_id = pendingId, recovery_allowed = true))
            fake.statusReply = LavaReply(ok = true, checkout_id = pendingId, status = "pending", recovery_allowed = true)
            val vm = fake.model(); runCurrent()
            assertTrue(vm.state.value.hasVerifiedActiveSubscription)
            assertTrue(vm.state.value.hasOtherPendingPayment)
            assertEquals(pendingId, vm.state.value.checkoutId)
            assertFalse(vm.state.value.recoveryAllowed)
            vm.chooseOtherPlans(); vm.requestNewPayment(); vm.confirmNewPayment(pendingId); vm.start(); vm.cancelRenewal(); runCurrent()
            assertFalse(vm.state.value.choosingPlans)
            assertEquals(0, fake.starts)
            assertEquals(0, fake.cancels)
            vm.refresh(); runCurrent()
            assertEquals(1, fake.checks)
            assertTrue(vm.state.value.hasVerifiedActiveSubscription)
            assertTrue(vm.state.value.hasOtherPendingPayment)
        }
    }

    @Test fun lateSecondPaidStatusRefreshesActiveCountAndDisallowsAmbiguousCancellation() = runTest(dispatcher) {
        val fake = Fake()
        val active = LavaSubscription("active", true, "2027-03-01T00:00:00Z", 1, 1)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = active, pending_checkout_id = 8))
        val vm = fake.model(); runCurrent()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = active.copy(active_count = 2, recovery_pending_count = 0), pending_checkout_id = null))
        fake.statusReply = LavaReply(ok = true, checkout_id = 8, status = "paid")
        vm.refresh(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedActiveSubscription)
        assertFalse(vm.state.value.hasOtherPendingPayment)
        assertEquals(2, vm.state.value.block?.subscription?.active_count)
        assertEquals(0, vm.state.value.checkoutId)
        assertEquals(2, fake.overviewReads)
        vm.cancelRenewal(); vm.start(); runCurrent()
        assertEquals(0, fake.cancels)
        assertEquals(0, fake.starts)
    }

    @Test fun failedOtherInvoiceDoesNotDiscardVerifiedActiveManagement() = runTest(dispatcher) {
        val fake = Fake()
        val active = LavaSubscription("active", true, "2027-03-01T00:00:00Z", 1, 1)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = active, pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = active.copy(recovery_pending_count = 0), pending_checkout_id = null))
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "failed")
        vm.refresh(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedActiveSubscription)
        assertFalse(vm.state.value.hasOtherPendingPayment)
        assertEquals(0, vm.state.value.checkoutId)
        assertEquals(0, fake.starts)
    }

    @Test fun cancelledExpiredOrZeroActiveAndUnacknowledgedOverviewNeverClaimActivePrecedence() = runTest(dispatcher) {
        for (subscription in listOf(
            LavaSubscription("cancelled", false, active_count = 0),
            LavaSubscription("expired", false, active_count = 0),
            LavaSubscription("active", true, active_count = 0))) {
            val fake = Fake()
            fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
                subscription = subscription, pending_checkout_id = 7))
            val vm = fake.model(); runCurrent()
            assertFalse(vm.state.value.hasVerifiedActiveSubscription)
            assertEquals(7, vm.state.value.checkoutId)
        }
        val fake = Fake()
        fake.overview = fake.overview.copy(ok = false, lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 1), pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        assertFalse(vm.state.value.hasVerifiedActiveSubscription)
        assertNull(vm.state.value.block)
    }

    @Test fun verifiedManagementIsNotReusedAcrossAccountGeneration() = runTest(dispatcher) {
        val fake = Fake()
        var generation = 1L
        val repo = LavaCheckoutRepository(fake, { ApiResult.Success("token") },
            sessionProof = { ApiResult.Success("token-$generation" to generation) },
            sessionCurrent = { it == generation })
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 1), pending_checkout_id = 7))
        val vm = LavaCheckoutViewModel(repo, "uz"); runCurrent()
        assertTrue(vm.state.value.hasVerifiedActiveSubscription)
        generation++
        vm.refresh(); runCurrent()
        assertFalse(vm.state.value.hasVerifiedActiveSubscription)
        assertNull(vm.state.value.block)
        assertEquals(0, fake.checks)
        assertEquals(0, fake.starts)
    }

    @Test fun verifiedPaidThroughCancelledLinkedSubscriptionRemainsManagementNotActiveOrRenewing() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("cancelled", false, "2027-03-01T00:00:00Z", 0, 1, has_paid_access = true),
            pending_checkout_id = 7))
        val vm = fake.model(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedPaidManagement)
        assertFalse(vm.state.value.hasVerifiedActiveSubscription)
        assertTrue(vm.state.value.hasOtherPendingPayment)
        vm.cancelRenewal(); vm.start(); vm.requestNewPayment(); runCurrent()
        assertEquals(0, fake.cancels)
        assertEquals(0, fake.starts)
    }

    @Test fun verifiedCanonicalNoPendingClearsStaleRememberedSiblingAfterBothPay() = runTest(dispatcher) {
        val fake = Fake()
        val active = LavaSubscription("active", true, "2027-03-01T00:00:00Z", 2, 0, has_paid_access = true)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            pending_checkout_id = 7, recovery_allowed = true, email = "learner@example.com"))
        val vm = fake.model(); runCurrent()
        fake.statusReply = LavaReply(ok = true, checkout_id = 7, status = "pending", recovery_allowed = true)
        vm.requestNewPayment(); runCurrent()
        fake.startReply.complete(Response.success(LavaReply(ok = true, checkout_id = 8, payment_url = "https://pay.lava.top/new")))
        vm.confirmNewPayment(7); runCurrent()
        assertEquals(7, vm.state.value.previousCheckoutId)
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = active, pending_checkout_id = null, recovery_allowed = false))
        fake.perInvoiceStatus[7] = LavaReply(ok = true, checkout_id = 7, status = "paid")
        vm.refresh(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedPaidManagement)
        assertFalse(vm.state.value.hasOtherPendingPayment)
        assertEquals(0, vm.state.value.checkoutId)
        assertEquals(0, vm.state.value.previousCheckoutId)
        assertEquals(2, vm.state.value.block?.subscription?.active_count)
    }

    @Test fun automaticOverviewReloadReusesAcknowledgedEntryButModeChangeAndFreshOwnerDoNot() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(provider_entry_id = 42, supports_provider_entry_refresh = true)
        val vm = fake.model(); runCurrent()
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42), fake.overviewContexts.map { it.provider_entry_id })
        vm.requestProviderClose(); runCurrent()
        fake.offer = fake.offer.copy(accepted = true)
        fake.overview = fake.overview.copy(provider_entry_id = 43)
        vm.claim(); runCurrent()
        assertEquals("exit_discount", fake.overviewContexts.last().mode)
        assertNull(fake.overviewContexts.last().provider_entry_id)
        assertNull(vm.state.value.providerEntryId) // never forward a discount opening to manual subscription.
        vm.load(); runCurrent()
        assertEquals(43, fake.overviewContexts.last().provider_entry_id)
        fake.model(); runCurrent()
        assertEquals("subscription", fake.overviewContexts.last().mode)
        assertNull(fake.overviewContexts.last().provider_entry_id)
    }

    @Test fun paidManagementWithRemoteLinkedPendingCountDoesNotInventLocalId() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 1,
                recovery_pending_count = 1, has_paid_access = true), pending_checkout_id = null))
        val vm = fake.model(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedPaidManagement)
        assertTrue(vm.state.value.hasOtherPendingPayment)
        assertEquals(0, vm.state.value.checkoutId)
        vm.cancelRenewal(); vm.refresh(); runCurrent()
        assertEquals(0, fake.cancels)
        assertEquals(0, fake.checks)
        fake.overview = fake.overview.copy(ok = false)
        vm.load(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedPaidManagement)
        assertTrue(vm.state.value.error)
        vm.cancelRenewal(); runCurrent()
        assertEquals(0, fake.cancels)
    }

    @Test fun linkedReviewIsNeverTreatedAsClearToBuyOrCancelEvenWithoutLocalId() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(lava = fake.overview.lava!!.copy(
            subscription = LavaSubscription("active", true, active_count = 1,
                has_paid_access = true, recovery_needs_review = true)))
        val vm = fake.model(); runCurrent()
        assertTrue(vm.state.value.hasVerifiedPaidManagement)
        assertTrue(vm.state.value.needsLinkedPaymentReview)
        assertTrue(vm.state.value.hasOtherPendingPayment)
        vm.cancelRenewal(); vm.requestNewPayment(); vm.start(); runCurrent()
        assertEquals(0, fake.cancels)
        assertEquals(0, fake.starts)
    }

    @Test fun absentCapabilityDecodesFalseAndLegacyOverviewOmitsEntryKeyOnWire() {
        val json = Json { ignoreUnknownKeys = true; explicitNulls = false }
        val old = json.decodeFromString(LavaOverview.serializer(),
            """{"ok":true,"provider_entry_id":42,"pro_analytics_version":1}""")
        assertEquals(42, old.provider_entry_id)
        assertFalse(old.supports_provider_entry_refresh)
        val actualNew = json.decodeFromString(LavaOverview.serializer(),
            """{"ok":true,"provider_entry_id":42,"supports_provider_entry_refresh":true}""")
        assertTrue(actualNew.supports_provider_entry_refresh)
        val request = json.encodeToString(LavaContext.serializer(), LavaContext("subscription", "course_limit"))
        assertFalse(request.contains("provider_entry_id"))
        assertTrue(json.encodeToString(LavaContext.serializer(), LavaContext("subscription", "course_limit", 42))
            .contains("provider_entry_id"))
    }

    @Test fun rolledBackServerRefusalRetriesOneLegacyOverviewThenRemainsDowngraded() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(provider_entry_id = 42, supports_provider_entry_refresh = true)
        val vm = fake.model(); runCurrent()
        fake.overview = fake.overview.copy(provider_entry_id = 43, supports_provider_entry_refresh = false)
        fake.refreshRefusal = 422 to """{"ok":false,"error":"invalid_request"}"""
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42, null), fake.overviewContexts.map { it.provider_entry_id })
        assertEquals(43, vm.state.value.providerEntryId) // still valid for the existing manual handoff
        assertFalse(vm.state.value.error)
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42, null, null), fake.overviewContexts.map { it.provider_entry_id })
        assertEquals(0, fake.starts)
        assertEquals(0, fake.cancels)
    }

    @Test fun rollbackFailureStillDowngradesAndNeverLoopsOnTheRejectedInput() = runTest(dispatcher) {
        val fake = Fake()
        fake.overview = fake.overview.copy(provider_entry_id = 42, supports_provider_entry_refresh = true)
        val vm = fake.model(); runCurrent()
        fake.refreshRefusal = 422 to """{"ok":false,"error":"invalid_request"}"""
        fake.overviewFailure = true
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42, null), fake.overviewContexts.map { it.provider_entry_id })
        assertTrue(vm.state.value.error)
        fake.overviewFailure = false
        fake.overview = fake.overview.copy(provider_entry_id = 43, supports_provider_entry_refresh = false)
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42, null, null), fake.overviewContexts.map { it.provider_entry_id })
        assertEquals(43, vm.state.value.providerEntryId)
    }

    @Test fun acceptedRefreshAndOtherRefusalsNeverTriggerLegacyRetry() = runTest(dispatcher) {
        for (refusal in listOf(
            400 to """{"ok":false,"error":"invalid_request"}""",
            422 to """{"ok":false,"error":"plan_unavailable"}""",
            422 to """{"ok":true,"error":"invalid_request"}""",
            422 to """{"ok":false,"error":"invalid_request","unexpected":1}""",
            503 to """{"ok":false,"error":"invalid_request"}""")) {
            val fake = Fake()
            fake.overview = fake.overview.copy(provider_entry_id = 42, supports_provider_entry_refresh = true)
            val vm = fake.model(); runCurrent()
            fake.refreshRefusal = refusal
            vm.load(); runCurrent()
            assertEquals(listOf(null, 42), fake.overviewContexts.map { it.provider_entry_id })
            assertTrue(vm.state.value.error)
        }
        val accepted = Fake()
        accepted.overview = accepted.overview.copy(provider_entry_id = 42, supports_provider_entry_refresh = true)
        val vm = accepted.model(); runCurrent()
        vm.load(); runCurrent()
        assertEquals(listOf(null, 42), accepted.overviewContexts.map { it.provider_entry_id })
        assertFalse(vm.state.value.error)
    }

}
