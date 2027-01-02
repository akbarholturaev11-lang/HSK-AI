package com.pomp.hskai.feature.subscription

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.pomp.hskai.core.network.ApiResult
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import java.net.URI

internal fun safeLavaPaymentUrl(value: String?): String? = runCatching {
    val uri = URI(value ?: return null)
    value.takeIf { uri.scheme == "https" && (uri.host == "lava.top" || uri.host?.endsWith(".lava.top") == true) &&
        uri.rawUserInfo == null && (uri.port == -1 || uri.port == 443) }
}.getOrNull()

internal fun validCheckoutEmail(value: String): Boolean =
    value.trim().let { it.length <= 254 && Regex("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$").matches(it) }

data class NativeLavaState(
    val loading: Boolean = true, val block: LavaBlock? = null, val busy: Boolean = false,
    val plan: String = "", val email: String = "", val mode: String = "subscription",
    val checkoutId: Int = 0, val status: String = "", val paymentUrl: String? = null,
    val launchUrl: String? = null, val error: Boolean = false,
    val paymentFailed: Boolean = false,
    val choosingPlans: Boolean = false,
    val waitTimedOut: Boolean = false,
    val previousPaymentNotice: Boolean = false,
    val recoveryAllowed: Boolean = false,
    val previousCheckoutId: Int = 0,
    val offer: ExitReply? = null, val closeRequested: Boolean = false,
    val uncertainStart: Boolean = false,
    val region: String = "",
    val currency: String = "",
    val providerEntryId: Int? = null,
    val analyticsSupported: Boolean = false,
) {
    val visiblePlans: List<LavaPlan> get() = block?.let {
        if (mode == "exit_discount" || currency.isBlank()) it.plans.filter { row -> row.amount != null }
        else it.providerPlans(currency)
    }.orEmpty()
}

class LavaCheckoutViewModel(
    private val repository: LavaCheckoutRepository, private val language: String,
    private val savedRegion: suspend () -> String? = { null },
    private val saveRegion: suspend (String) -> Unit = {},
    private val regionHint: () -> String = { "other" },
    private val telemetry: ProCheckoutTelemetry? = null,
    /** The learner left the limit sheet itself: only this offer is open, no plans behind it. */
    private val exitOffer: ExitReply? = null,
) : ViewModel() {
    private val _state = MutableStateFlow(NativeLavaState(offer = exitOffer))
    val state = _state.asStateFlow()
    private var generation = 0
    private var offerAsked = exitOffer != null
    private var returnToAppAfterStatus = false
    private var resumeAfterStatus = false
    private var pendingWait: Job? = null
    private var waitingInvoice = 0
    private var overviewInFlight = false
    private var refreshAfterOverview = false
    private val _closeEvents = MutableSharedFlow<Unit>(extraBufferCapacity = 1)
    val closeEvents = _closeEvents.asSharedFlow()
    init { if (exitOffer == null) load() else telemetry?.record("exit_offered", method = "lava") }

    fun load() {
        if (_state.value.busy || overviewInFlight) return
        overviewInFlight = true
        val current = ++generation
        _state.update { it.copy(loading = true, error = false) }
        viewModelScope.launch {
            val region = _state.value.region.ifBlank {
                runCatching { savedRegion() }.getOrNull()?.takeIf { it in CHECKOUT_REGIONS } ?: regionHint()
            }
            val result = repository.providerOverview(_state.value.mode)
            overviewInFlight = false
            when (result) {
                is ApiResult.Success -> if (current == generation) _state.update { old ->
                    // An unresolved invoice remains canonical even when the learner browses other plans.
                    val block = result.value.lava
                    val canonical = block?.pending_checkout_id
                    val id = if (old.uncertainStart && result.value.ok && canonical != null) canonical
                        else old.checkoutId.takeIf { it > 0 } ?: canonical ?: 0
                    val recoveryAllowed = result.value.ok && id > 0 && id == canonical &&
                        (result.value.recovery_allowed || block?.recovery_allowed == true)
                    val selected = old.copy(loading = false, block = block, region = old.region.ifBlank { region },
                        analyticsSupported = result.value.ok && result.value.pro_analytics_version == 1,
                        providerEntryId = result.value.provider_entry_id?.takeIf { it > 0 && result.value.ok && old.mode == "subscription" },
                        currency = if (old.mode == "exit_discount") "" else block?.currencyFor(old.region.ifBlank { region }).orEmpty())
                    selected.copy(
                        plan = old.plan.takeIf { plan -> selected.visiblePlans.any { it.plan_type == plan } }
                            ?: selected.visiblePlans.firstOrNull()?.plan_type.orEmpty(),
                        email = block?.email?.takeIf(String::isNotBlank) ?: old.email, checkoutId = id,
                        status = if (id != old.checkoutId) { if (id > 0) "pending" else "" } else old.status.ifBlank { if (id > 0) "pending" else "" },
                        paymentUrl = old.paymentUrl.takeIf { id > 0 && id == old.checkoutId },
                        waitTimedOut = recoveryAllowed || (id == old.checkoutId && old.waitTimedOut),
                        recoveryAllowed = recoveryAllowed,
                        previousCheckoutId = if (old.checkoutId > 0 && id != old.checkoutId) old.checkoutId
                            else old.previousCheckoutId.takeIf { it != id } ?: 0,
                        previousPaymentNotice = old.previousPaymentNotice && id == old.checkoutId,
                        uncertainStart = old.uncertainStart && !result.value.ok,
                        error = !result.value.ok || (old.mode == "exit_discount" && block == null))
                }
                is ApiResult.Failure -> if (current == generation) _state.update { it.copy(loading = false, error = true) }
            }
            armPendingWait()
            if (refreshAfterOverview) {
                refreshAfterOverview = false
                refresh()
            }
        }
    }

    /** UX deadline only; never mutate invoice status. Keep a single deadline per visible invoice. */
    private fun armPendingWait() {
        val id = state.value.checkoutId
        if (id <= 0 || state.value.status != "pending") {
            pendingWait?.cancel()
            waitingInvoice = 0
            return
        }
        if (waitingInvoice == id) return
        waitingInvoice = id
        pendingWait?.cancel()
        pendingWait = viewModelScope.launch {
            delay(120_000)
            if (state.value.checkoutId == id && state.value.status == "pending")
                _state.update { it.copy(waitTimedOut = true) }
        }
    }

    fun chooseRegion(region: String, persist: Boolean = true) {
        val old = _state.value
        if (region !in CHECKOUT_REGIONS || old.loading || old.busy || old.checkoutId > 0 ||
            old.uncertainStart || old.mode != "subscription" || old.block?.subscription != null) return
        val selected = old.copy(region = region, currency = old.block?.currencyFor(region).orEmpty(), error = false)
        _state.value = selected.copy(plan = selected.plan.takeIf { plan -> selected.visiblePlans.any { it.plan_type == plan } }
            ?: selected.visiblePlans.firstOrNull()?.plan_type.orEmpty())
        if (persist) viewModelScope.launch { runCatching { saveRegion(region) } }
    }

    fun email(value: String) { if (!_state.value.busy) _state.update { it.copy(email = value.take(254)) } }
    fun chooseProviderPlan(value: String, userAction: Boolean = true) {
        if ((!_state.value.busy || _state.value.checkoutId > 0) && _state.value.visiblePlans.any { it.plan_type == value && it.amount != null }) {
            _state.update { it.copy(plan = value, error = false) }
            if (userAction) telemetry?.record("plan_selected", value, "lava")
        }
    }
    fun start() = start(null)

    fun confirmNewPayment(recoveryCheckoutId: Int) {
        val old = state.value
        // Confirmation is tied to the exact invoice on the warning, never a stale account or newer invoice.
        if (!old.previousPaymentNotice || !old.recoveryAllowed || old.checkoutId != recoveryCheckoutId ||
            old.uncertainStart || old.status != "pending") return
        start(recoveryCheckoutId)
    }

    fun dismissNewPayment() {
        _state.update { it.copy(previousPaymentNotice = false) }
    }

    private fun start(recoveryCheckoutId: Int?) {
        val old = _state.value
        val recovering = recoveryCheckoutId != null
        if (old.closeRequested || old.loading || old.busy || old.error || !validCheckoutEmail(old.email) ||
            (!recovering && old.checkoutId > 0) || old.uncertainStart || old.block?.subscription != null ||
            (!recovering && old.block?.blocked_reason != null) ||
            old.visiblePlans.none { it.plan_type == old.plan && it.amount != null }) return
        _state.update { it.copy(busy = true, error = false, paymentFailed = false, choosingPlans = false,
            waitTimedOut = if (recovering) it.waitTimedOut else false, previousPaymentNotice = false) }
        viewModelScope.launch {
            val reply = repository.start(old.plan, old.email.trim(), old.mode, language,
                old.currency.takeIf { old.mode == "subscription" && it.isNotBlank() },
                telemetry.takeIf { old.analyticsSupported }, recoveryCheckoutId)
            if (_state.value.closeRequested) return@launch
            when (reply) {
                is ApiResult.Success -> {
                    val value = reply.value
                    val url = safeLavaPaymentUrl(value.payment_url)
                    if (!value.ok || (url == null && value.status != "paid")) telemetry?.record("checkout_failed", old.plan, "lava")
                    val id = value.checkout_id.takeIf { it > 0 } ?: old.checkoutId
                    val started = value.ok && value.checkout_id > 0
                    val replaced = started && id != old.checkoutId
                    _state.update { it.copy(busy = false, checkoutId = id,
                        status = if (started && value.status == "paid") "paid" else if (id > 0) "pending" else "",
                        paymentUrl = if (replaced || started) url else old.paymentUrl,
                        launchUrl = url.takeIf { started && value.status != "paid" },
                        recoveryAllowed = false,
                        previousCheckoutId = if (recovering && replaced) old.checkoutId else old.previousCheckoutId,
                        waitTimedOut = if (replaced) false else old.waitTimedOut,
                        uncertainStart = !started, error = !started || (url == null && value.status != "paid")) }
                    armPendingWait()
                    if (recovering && !started) {
                        refreshAfterOverview = true
                        load()
                    }
                }
                is ApiResult.Failure -> {
                    telemetry?.record("checkout_failed", old.plan, "lava")
                    // A provider invoice may exist even if its HTTP reply was lost.
                    // Re-read canonical pending ID before offering another start.
                    _state.update { it.copy(busy = false, error = true, uncertainStart = true,
                        recoveryAllowed = false) }
                    if (recovering) {
                        refreshAfterOverview = true
                        load()
                    }
                }
            }
        }
    }
    /** Browser return is navigation, never proof. Keep the waiting/status view for pending. */
    fun browserReturned() {
        if (_state.value.checkoutId <= 0) return
        if (_state.value.status == "paid") { close(); return }
        returnToAppAfterStatus = true
        refresh()
    }

    /** Browse freely, keeping the existing invoice alive and new charges fenced. */
    fun chooseOtherPlans() {
        val old = _state.value
        if (old.checkoutId <= 0 || old.status == "paid" || old.closeRequested) return
        _state.update { it.copy(choosingPlans = true) }
    }

    /** An explicit new-payment choice checks the same invoice before enabling a sale. */
    fun requestNewPayment() {
        val old = state.value
        if (old.checkoutId <= 0 || old.status == "paid" || old.closeRequested) return
        _state.update { it.copy(previousPaymentNotice = true, choosingPlans = true) }
        refresh()
    }

    fun showExisting() { _state.update { it.copy(choosingPlans = false, previousPaymentNotice = false) } }

    fun resumeExisting() {
        val old = state.value
        if (old.checkoutId <= 0 || old.status == "paid") return
        _state.update { it.copy(choosingPlans = false, previousPaymentNotice = false) }
        resumeAfterStatus = true
        refresh()
    }

    fun refresh() {
        val old = _state.value
        if (old.busy || old.checkoutId <= 0 || old.status == "paid" || old.closeRequested) return
        _state.update { it.copy(busy = true, error = false) }
        viewModelScope.launch {
            if (old.previousCheckoutId > 0 && old.previousCheckoutId != old.checkoutId) {
                val previous = repository.status(old.previousCheckoutId)
                if (_state.value.closeRequested || _state.value.checkoutId != old.checkoutId) return@launch
                if (previous is ApiResult.Success && previous.value.ok && previous.value.checkout_id == old.previousCheckoutId) {
                    if (previous.value.status == "paid") {
                        _state.update { it.copy(busy = false, status = "paid", recoveryAllowed = false,
                            checkoutId = old.previousCheckoutId, previousCheckoutId = old.checkoutId,
                            paymentUrl = null, launchUrl = null,
                            previousPaymentNotice = false, choosingPlans = false, error = false) }
                        armPendingWait()
                        return@launch
                    }
                    if (previous.value.status in setOf("failed", "cancelled", "expired"))
                        _state.update { it.copy(previousCheckoutId = 0) }
                }
            }
            val reply = repository.status(old.checkoutId)
            if (_state.value.closeRequested || _state.value.checkoutId != old.checkoutId) return@launch
            when (reply) {
                is ApiResult.Success -> {
                    // A failed/empty response must not replace a previously verified state.
                    val verified = reply.value.ok && reply.value.checkout_id == old.checkoutId &&
                        reply.value.status in setOf("pending", "paid", "failed", "cancelled", "expired")
                    val resume = resumeAfterStatus && verified && reply.value.status == "pending"
                    resumeAfterStatus = false
                    val failed = verified && reply.value.status in setOf("failed", "cancelled", "expired")
                    if (failed) telemetry?.record("checkout_failed", old.plan, "lava")
                    if (verified && returnToAppAfterStatus) {
                        returnToAppAfterStatus = false
                        if (reply.value.status == "paid") {
                            _state.update { it.copy(status = "paid", error = false) }
                            armPendingWait()
                            close()
                            return@launch
                        }
                    }
                    if (failed) {
                        // Only a server-confirmed terminal unpaid result permits a new attempt;
                        // a fresh overview must also acknowledge that no other invoice remains.
                        _state.update { it.copy(busy = false, checkoutId = 0, status = "",
                            paymentUrl = null, launchUrl = null, paymentFailed = true,
                            choosingPlans = true, uncertainStart = true, waitTimedOut = false,
                            previousPaymentNotice = false, recoveryAllowed = false) }
                        armPendingWait()
                        load()
                    } else _state.update {
                        it.copy(busy = false, status = if (verified) reply.value.status else it.status,
                            paymentUrl = if (verified) safeLavaPaymentUrl(reply.value.payment_url) ?: it.paymentUrl else it.paymentUrl,
                            launchUrl = if (resume) safeLavaPaymentUrl(reply.value.payment_url) ?: safeLavaPaymentUrl(it.paymentUrl) else it.launchUrl,
                            choosingPlans = if (verified && reply.value.status == "paid") false else it.choosingPlans,
                            previousPaymentNotice = if (verified && reply.value.status == "paid") false else it.previousPaymentNotice,
                            recoveryAllowed = verified && reply.value.status == "pending" && reply.value.recovery_allowed,
                            waitTimedOut = it.waitTimedOut || (verified && reply.value.recovery_allowed),
                            error = !verified)
                    }
                    armPendingWait()
                }
                is ApiResult.Failure -> {
                    resumeAfterStatus = false
                    _state.update { it.copy(busy = false, error = true, recoveryAllowed = false) }
                }
            }
        }
    }
    fun cancelRenewal() {
        if (_state.value.busy || (_state.value.block?.subscription?.active_count ?: 0) > 1) return
        _state.update { it.copy(busy = true, error = false) }
        viewModelScope.launch {
            when (val reply = repository.cancel()) {
                is ApiResult.Success -> {
                    _state.update { it.copy(busy = false, error = !reply.value.ok) }
                    if (reply.value.ok) load()
                }
                is ApiResult.Failure -> {
                    _state.update { it.copy(busy = false, error = true) }
                    load()
                }
            }
        }
    }
    fun urlOpened(success: Boolean) { _state.update { it.copy(launchUrl = null, error = !success) } }
    fun reopenPayment() { _state.update { it.copy(launchUrl = it.paymentUrl) } }
    fun requestProviderClose() {
        val old = _state.value
        if (old.busy) return
        if (offerAsked || old.checkoutId > 0 || old.block?.subscription != null || old.block == null) {
            close(); return
        }
        offerAsked = true
        _state.update { it.copy(busy = true) }
        viewModelScope.launch {
            when (val reply = repository.exitOffer("view")) {
                is ApiResult.Success -> {
                    val offer = reply.value.takeIf { it.ok && it.available && it.percent == 20 }
                    _state.update { it.copy(busy = false, offer = offer) }
                    if (offer != null) telemetry?.record("exit_offered", old.plan, "lava")
                    if (offer == null) close()
                }
                is ApiResult.Failure -> close()
            }
        }
    }
    fun dismissOffer() {
        if (!_state.value.busy) {
            if (_state.value.offer != null) telemetry?.record("exit_declined", _state.value.plan, "lava")
            _state.update { it.copy(offer = null) }
            if (exitOffer != null) close()
        }
    }
    fun declineOffer() {
        if (_state.value.busy) return
        dismissOffer()
        if (exitOffer == null) close()
    }
    fun close() {
        returnToAppAfterStatus = false
        resumeAfterStatus = false
        pendingWait?.cancel()
        _state.update { it.copy(busy = false, offer = null, closeRequested = true) }
        _closeEvents.tryEmit(Unit)
    }
    fun claim() {
        if (_state.value.busy) return
        _state.update { it.copy(busy = true, error = false) }
        viewModelScope.launch {
            when (val reply = repository.exitOffer("claim")) {
                is ApiResult.Success -> {
                    val accepted = reply.value.ok && reply.value.available && reply.value.accepted
                    _state.update { it.copy(busy = false, offer = if (accepted) null else it.offer,
                        mode = if (accepted) "exit_discount" else it.mode, error = !accepted) }
                    if (accepted) { telemetry?.record("exit_claimed", _state.value.plan, "lava"); load() }
                }
                is ApiResult.Failure -> _state.update { it.copy(busy = false, error = true) }
            }
        }
    }
}
