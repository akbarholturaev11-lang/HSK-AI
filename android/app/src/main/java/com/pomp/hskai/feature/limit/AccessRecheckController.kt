package com.pomp.hskai.feature.limit

import com.pomp.hskai.core.network.ApiError
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

internal data class AccessRecheckState(
    val running: Boolean = false,
    val completed: Boolean = false,
    val error: ApiError? = null,
) {
    fun foundNoAccess(accessActive: Boolean): Boolean = completed && !running && error == null && !accessActive
}

/** One active recheck per account. Completion denotes server reads, not a Compose frame. */
internal class AccessRecheckController {
    private val _state = MutableStateFlow(AccessRecheckState())
    val state = _state.asStateFlow()
    private var job: Job? = null
    private var generation = 0

    fun start(scope: CoroutineScope, read: suspend () -> ApiError?) {
        if (_state.value.running) return
        val current = ++generation
        _state.value = AccessRecheckState(running = true)
        job = scope.launch {
            val result = try { read() }
            catch (cancelled: CancellationException) { throw cancelled }
            catch (_: Exception) { ApiError.Unknown }
            if (current == generation) _state.value = AccessRecheckState(completed = true, error = result)
        }
    }

    fun clearResult() {
        if (!_state.value.running) _state.value = AccessRecheckState()
    }

    fun cancel() {
        generation++
        job?.cancel()
        _state.value = AccessRecheckState()
    }
}

/** The last verified observation, not an access grant. Unknown reads cannot manufacture a transition. */
internal class VerifiedAccessTransition {
    private var previous: Boolean? = null

    fun observe(verifiedActive: Boolean?): Boolean {
        if (verifiedActive == null) return false
        val opened = previous == false && verifiedActive
        previous = verifiedActive
        return opened
    }
}
