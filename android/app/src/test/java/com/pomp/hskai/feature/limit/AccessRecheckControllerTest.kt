package com.pomp.hskai.feature.limit

import com.pomp.hskai.core.network.ApiError
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Test

/** Shared by Direct and Play; completion is independent of intermediate Compose frames. */
@OptIn(ExperimentalCoroutinesApi::class)
class AccessRecheckControllerTest {
    @Test fun doubleTapJoinsTheSameCheckAndWaitsForAllReads() = runTest {
        val controller = AccessRecheckController()
        val map = CompletableDeferred<Unit>()
        val trial = CompletableDeferred<ApiError?>()
        var reads = 0
        repeat(2) { controller.start(this) { reads++; map.await(); trial.await() } }
        runCurrent()
        assertEquals(1, reads)
        assertTrue(controller.state.value.running)
        map.complete(Unit); runCurrent()
        assertFalse(controller.state.value.completed)
        trial.complete(null); runCurrent()
        assertTrue(controller.state.value.completed)
        assertFalse(controller.state.value.running)
        assertNull(controller.state.value.error)
    }

    @Test fun onlyVerifiedInactiveAccessReportsNoSubscription() {
        assertFalse(AccessRecheckState().foundNoAccess(false))
        assertFalse(AccessRecheckState(running = true).foundNoAccess(false))
        assertFalse(AccessRecheckState(completed = true, error = ApiError.Unknown).foundNoAccess(false))
        val success = AccessRecheckState(completed = true)
        assertFalse(success.foundNoAccess(true)) // active paid/trial, even under another quota
        assertTrue(success.foundNoAccess(false))
    }

    @Test fun failedCheckIsNotReportedAsNoChangeAndOldSessionIsCanceled() = runTest {
        val controller = AccessRecheckController()
        controller.start(this) { ApiError.Unknown }; runCurrent()
        assertEquals(ApiError.Unknown, controller.state.value.error)
        val oldResponse = CompletableDeferred<ApiError?>()
        controller.start(this) { oldResponse.await() }; runCurrent()
        controller.cancel()
        controller.start(this) { null }; runCurrent()
        oldResponse.complete(ApiError.Unknown); runCurrent()
        assertTrue(controller.state.value.completed)
        assertNull(controller.state.value.error)
    }
    @Test fun transientTrialClearAndFailedReadDoNotCreateAccessTransition() {
        val observed = VerifiedAccessTransition()
        assertFalse(observed.observe(true))
        assertFalse(observed.observe(null))
        assertFalse(observed.observe(true))
        assertFalse(observed.observe(null))
        assertFalse(observed.observe(false))
        assertFalse(observed.observe(null))
        assertTrue(observed.observe(true))
        assertFalse(observed.observe(true))
    }

}
