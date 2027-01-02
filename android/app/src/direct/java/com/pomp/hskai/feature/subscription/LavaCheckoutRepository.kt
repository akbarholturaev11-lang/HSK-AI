package com.pomp.hskai.feature.subscription

import com.pomp.hskai.core.auth.AuthRepository
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.core.diagnostics.DiagTags
import com.pomp.hskai.core.network.apiCall
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.Headers
import retrofit2.http.POST

@Serializable
data class LavaContext(val mode: String = "subscription", val origin: String = "", val provider_entry_id: Int? = null)
@Serializable
data class LavaStart(val plan_type: String, val email: String, val mode: String, val language: String, val currency: String? = null,
    val attempt_id: String? = null, val ui_source: String? = null,
    val recovery_checkout_id: Int? = null, val confirm_new_payment: Boolean = false)
@Serializable
data class LavaId(val checkout_id: Int)
@Serializable
data class ExitAction(val action: String, val source: String? = null)
@Serializable
data class LavaPlan(val plan_type: String = "", val months: Int = 0, val days: Int = 0,
    val amount: String? = null, val currency: String = "", val base_amount: String? = null, val discount_percent: Int? = null)
@Serializable
data class LavaSubscription(val status: String = "", val auto_renew: Boolean = false, val pro_until: String? = null, val active_count: Int = 1, val recovery_pending_count: Int = 0, val has_paid_access: Boolean? = null, val recovery_needs_review: Boolean = false)
@Serializable
data class LavaBlock(val mode: String = "manual_only", val plans: List<LavaPlan> = emptyList(),
    val blocked_reason: String? = null, val subscription: LavaSubscription? = null, val email: String? = null,
    val pending_checkout_id: Int? = null, val currency: String = "",
    val plans_by_currency: Map<String, List<LavaPlan>> = emptyMap(), val recovery_allowed: Boolean = false)
@Serializable
data class LavaOverview(val ok: Boolean = false, val lava: LavaBlock? = null, val provider_entry_id: Int? = null,
    val pro_analytics_version: Int = 0, val recovery_allowed: Boolean = false,
    // Older servers also return provider_entry_id for manual handoff but reject it as overview input.
    val supports_provider_entry_refresh: Boolean = false)
@Serializable
data class LavaReply(val ok: Boolean = false, val checkout_id: Int = 0, val payment_url: String? = null,
    val status: String = "", val pro_until: String? = null, val error: String? = null, val recovery_allowed: Boolean = false)
@Serializable
data class ExitReply(val ok: Boolean = false, val available: Boolean = false, val accepted: Boolean = false,
    val percent: Int = 0, val expires_at: String? = null)

/** This transport and its consumers are compiled only into Direct. Headers are capability declarations, not identity. */
interface AndroidLavaApi {
    @Headers("X-HSK-Android-Channel: direct", "X-HSK-Lava-Capability: 1")
    @POST("api/v3/android/subscription/lava/overview")
    suspend fun providerOverview(@retrofit2.http.Header("Authorization") auth: String, @Body body: LavaContext): Response<LavaOverview>
    @Headers("X-HSK-Android-Channel: direct", "X-HSK-Lava-Capability: 1")
    @POST("api/v3/android/subscription/lava/start")
    suspend fun start(@retrofit2.http.Header("Authorization") auth: String, @Body body: LavaStart): Response<LavaReply>
    @Headers("X-HSK-Android-Channel: direct", "X-HSK-Lava-Capability: 1")
    @POST("api/v3/android/subscription/lava/status")
    suspend fun status(@retrofit2.http.Header("Authorization") auth: String, @Body body: LavaId): Response<LavaReply>
    @Headers("X-HSK-Android-Channel: direct", "X-HSK-Lava-Capability: 1")
    @POST("api/v3/android/subscription/lava/cancel")
    suspend fun cancel(@retrofit2.http.Header("Authorization") auth: String, @Body body: Map<String, String>): Response<LavaReply>
    @Headers("X-HSK-Android-Channel: direct", "X-HSK-Lava-Capability: 1")
    @POST("api/v3/android/subscription/lava/exit-offer")
    suspend fun exitOffer(@retrofit2.http.Header("Authorization") auth: String, @Body body: ExitAction): Response<ExitReply>
}

class LavaCheckoutRepository(private val api: AndroidLavaApi,
    private val token: suspend () -> ApiResult<String>, private val expired: suspend () -> Unit = {}, private val origin: String = "",
    private val sessionProof: (suspend () -> ApiResult<Pair<String, Long>>)? = null,
    private val sessionCurrent: suspend (Long) -> Boolean = { true },
    private val sessionExpired: suspend (Long) -> Unit = {},
) {
    private var openingGeneration: Long? = null
    private var providerEntryRefreshSupported = false

    private suspend fun <T : Any> call(block: suspend (String) -> Response<T>): ApiResult<T> {
        val proof = sessionProof
        val generation: Long?
        val auth: String
        if (proof != null) {
            when (val value = proof()) {
                is ApiResult.Failure -> return value
                is ApiResult.Success -> {
                    auth = value.value.first
                    generation = value.value.second
                }
            }
            if (openingGeneration == null) openingGeneration = generation
            if (openingGeneration != generation || !sessionCurrent(generation ?: return ApiResult.Failure(ApiError.SessionExpired))) return ApiResult.Failure(ApiError.SessionExpired)
        } else {
            generation = null
            auth = when (val value = token()) {
                is ApiResult.Failure -> return value
                is ApiResult.Success -> value.value
            }
        }
        val result = withTimeoutOrNull(20_000) { apiCall(DiagTags.PAYMENT, auth) { block("Bearer $auth") } } ?: ApiResult.Failure(ApiError.Timeout)
        currentCoroutineContext().ensureActive()
        if (generation != null && !sessionCurrent(generation)) return ApiResult.Failure(ApiError.SessionExpired)
        if (result is ApiResult.Failure && result.error is ApiError.SessionExpired) {
            if (generation != null) sessionExpired(generation) else expired()
        }
        return result
    }
    companion object {
        internal fun forSession(api: AndroidLavaApi, auth: AuthRepository, origin: String) =
            LavaCheckoutRepository(api, auth::accessToken, origin = origin,
                sessionProof = {
                    when (val value = auth.authenticatedSession()) {
                        is ApiResult.Success -> ApiResult.Success(value.value.token to value.value.generation)
                        is ApiResult.Failure -> value
                    }
                },
                sessionCurrent = auth::sessionIsCurrent, sessionExpired = auth::invalidateSessionIfCurrent)
    }
    suspend fun canLaunchForOpeningSession(): Boolean =
        if (sessionProof == null) true else openingGeneration?.let { sessionCurrent(it) } == true

    /**
     * Only an acknowledged capability permits the quiet-refresh input. On a server
     * rollback, the older strict parser rejects the extra key before recording any
     * entry. Retry that precise refusal once without the key, never an ambiguous
     * transport or accepted response, and keep the mount downgraded until advertised again.
     */
    suspend fun providerOverview(mode: String, providerEntryId: Int? = null): ApiResult<LavaOverview> {
        val entry = providerEntryId?.takeIf { providerEntryRefreshSupported && it > 0 }
        val result = call { bearer ->
            val response = api.providerOverview(bearer, LavaContext(mode, origin, entry))
            if (entry != null && isLegacyOverviewRefusal(response)) {
                providerEntryRefreshSupported = false
                currentCoroutineContext().ensureActive()
                if (canLaunchForOpeningSession()) {
                    response.errorBody()?.close()
                    api.providerOverview(bearer, LavaContext(mode, origin))
                } else response
            } else response
        }
        if (result is ApiResult.Success && result.value.ok)
            providerEntryRefreshSupported = result.value.supports_provider_entry_refresh
        else if (result is ApiResult.Failure && result.error is ApiError.SessionExpired)
            providerEntryRefreshSupported = false
        return result
    }

    private fun isLegacyOverviewRefusal(response: Response<LavaOverview>): Boolean {
        if (response.code() != 422) return false
        val body = response.errorBody() ?: return false
        val length = body.contentLength()
        if (length !in 1L..1024L || body.contentType()?.subtype != "json") return false
        // Peek a small bounded envelope: nonmatching failures remain untouched for
        // the normal shared API error parser, and no raw payload is logged.
        return runCatching {
            val json = Json.parseToJsonElement(body.source().peek().readUtf8(length)) as? JsonObject
            json != null && json.keys == setOf("ok", "error") &&
                json["ok"] == JsonPrimitive(false) && json["error"] == JsonPrimitive("invalid_request")
        }.getOrDefault(false)
    }

    suspend fun start(plan: String, email: String, mode: String, language: String, currency: String? = null,
        telemetry: ProCheckoutTelemetry? = null, recoveryCheckoutId: Int? = null) =
        call { bearer ->
            val attribution = telemetry?.takeIf { it.ownsSession(bearer.removePrefix("Bearer ")) }
            api.start(bearer, LavaStart(plan, email, mode, language, currency, attribution?.attemptId, attribution?.source,
                recoveryCheckoutId, confirm_new_payment = recoveryCheckoutId != null))
        }
    suspend fun status(id: Int) = call { api.status(it, LavaId(id)) }
    suspend fun cancel() = call { api.cancel(it, emptyMap()) }
    /** The server gives the 20% offer only to a learner who stopped at a limit, so it hears where. */
    suspend fun exitOffer(action: String) = call { api.exitOffer(it, ExitAction(action, origin.takeIf(String::isNotBlank))) }
}
