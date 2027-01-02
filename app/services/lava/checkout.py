"""Buyer-facing lava.top checkout: overview block, start, status, cancel.

Provider IO never runs inside a DB transaction. ``start`` reserves a local row
under the user lock first (so parallel taps cannot create two subscriptions),
calls lava, then stores the real contract id.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from sqlalchemy import and_, func, or_, select

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.db.models.lava import LavaInvoice
from app.db.models.user_identity import UserIdentity
from app.repositories.payment_repo import PaymentRepository
from app.repositories.user_repo import UserRepository
from app.services.discount_service import DiscountService
from app.services.lava import events, ledger
from app.services.lava.client import LavaError
from app.services.lava.config import LavaConfig, LavaConfigService, effective_mode
from app.services.lava.terms import LAVA_PAYMENT_METHOD, LAVA_SOURCES, LOCAL_CONTRACT_PREFIX, is_uuid, normalize_email
from app.services.user_access_state_service import UserAccessStateService

logger = logging.getLogger(__name__)

RESERVATION_SECONDS = 90
STARTS_PER_HOUR = 6
STATUS_RECHECK_SECONDS = 8
ANDROID_RECOVERY_SECONDS = 120
# lava's payment widget supports EN/RU/ES only; RU is the closest for UZ/RU/TJ buyers.
BUYER_LANGUAGE = "RU"


class LavaCheckoutError(Exception):
    def __init__(self, code: str, status: int = 409):
        super().__init__(code)
        self.code = code
        self.status = status


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    value = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    return value.astimezone(timezone.utc).isoformat()


DISCOUNT_MODES = ("referral_discount", "admin_discount", "feedback_discount", "exit_discount")
CHECKOUT_CONTEXT_MODES = ("", "subscription", *DISCOUNT_MODES)


@dataclass(frozen=True)
class LavaDiscount:
    source: str
    percent: int
    campaign_id: int | None
    promo_code: str


def discounted(amount: Decimal | None, percent: int) -> Decimal | None:
    if amount is None:
        return None
    return (amount * Decimal(100 - percent) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _active_subscription_clause(user_id: int):
    return and_(
        LavaInvoice.user_id == user_id, LavaInvoice.kind.in_(("first", "external")),
        LavaInvoice.status.in_(ledger.GRANTED_STATUSES),
        or_(LavaInvoice.subscription_status.is_(None), LavaInvoice.subscription_status == "active"),
    )


ANDROID_TERMINAL_REASONS = ("catalog_unavailable", "catalog_price_unavailable", "create_rejected", "recovery_aborted_paid")


def android_unresolved_first_clause(user_id: int):
    """Age is not evidence of failure. Historical local expiry is unresolved.

    A definitive local pre-create rejection is safe; an uncertain provider
    POST (even if stored as failed) and an aging reservation are not.
    """
    return and_(
        LavaInvoice.user_id == user_id,
        LavaInvoice.kind == "first",
        LavaInvoice.status.in_(ledger.APPLICABLE_STATUSES),
        LavaInvoice.provider_failed_at.is_(None),
        or_(LavaInvoice.review_reason.is_(None),
            ~LavaInvoice.review_reason.in_(ANDROID_TERMINAL_REASONS)),
    )


def explicit_recovery_member_clause(user_id: int):
    parents = select(LavaInvoice.recovery_parent_id).where(
        LavaInvoice.user_id == user_id, LavaInvoice.recovery_parent_id.is_not(None)
    ).correlate(None)
    return and_(LavaInvoice.user_id == user_id,
                or_(LavaInvoice.recovery_parent_id.is_not(None), LavaInvoice.id.in_(parents)))


def recovery_related_member_clause(user_id: int):
    """Explicit recovery pair or a legacy collision requested by its owner."""
    return and_(LavaInvoice.user_id == user_id,
                or_(explicit_recovery_member_clause(user_id),
                    LavaInvoice.android_reconcile_requested_at.is_not(None)))


def legacy_android_collision_clause(user_id: int, *, marked: bool = True):
    return and_(
        android_unresolved_first_clause(user_id),
        # Include the known ordinary Direct sibling of a legacy web
        # collision; the request guard below still requires a real web row.
        LavaInvoice.source.in_(("pwa", "miniapp", "android")),
        ~explicit_recovery_member_clause(user_id),
        LavaInvoice.android_reconcile_requested_at.is_not(None) if marked else True,
        ~LavaInvoice.contract_id.like(f"{LOCAL_CONTRACT_PREFIX}%"),
    )


def android_recovery_reconcile_clause():
    """Only known first contracts kept live by an explicit Direct path.

    No account-wide/historical legacy sweep; unmarked ordinary legacy rows
    retain their previous worker and admin behavior.
    """
    originals = select(LavaInvoice.recovery_parent_id).where(
        LavaInvoice.recovery_parent_id.is_not(None)).correlate(None)
    return and_(
        LavaInvoice.kind == "first",
        LavaInvoice.status.in_(ledger.APPLICABLE_STATUSES),
        LavaInvoice.provider_failed_at.is_(None),
        ~LavaInvoice.contract_id.like(f"{LOCAL_CONTRACT_PREFIX}%"),
        or_(LavaInvoice.source == "android", LavaInvoice.id.in_(originals),
            LavaInvoice.recovery_parent_id.is_not(None),
            LavaInvoice.android_reconcile_requested_at.is_not(None)),
        or_(LavaInvoice.review_reason.is_(None),
            ~LavaInvoice.review_reason.in_(ANDROID_TERMINAL_REASONS)),
    )


async def request_legacy_android_reconciliation(session_factory, user_id: int) -> None:
    # Ordinary/repeated views need no write lock. Probe the indexed account
    # for at least one unmarked candidate and two possible known contracts;
    # this is only a hint, never the authorization or final eligibility test.
    candidate = legacy_android_collision_clause(user_id, marked=False)
    async with session_factory() as session:
        legacy = await session.scalar(select(LavaInvoice.id).where(
            candidate, LavaInvoice.source.in_(("pwa", "miniapp")),
            func.length(LavaInvoice.contract_id) == 36).limit(1))
        if legacy is None:
            # Pure Direct already has the bounded reconciliation worker.
            # Do not enroll those unrelated histories into legacy groups.
            return
        unmarked = await session.scalar(select(LavaInvoice.id).where(
            candidate, LavaInvoice.android_reconcile_requested_at.is_(None),
            func.length(LavaInvoice.contract_id) == 36).limit(1))
        if unmarked is None:
            return
        candidates = list((await session.execute(select(LavaInvoice.id).where(
            candidate, func.length(LavaInvoice.contract_id) == 36).limit(2))).scalars())
        if len(candidates) < 2:
            return
    # Use the same canonical user lock as checkout reservation/paid grant.
    # Stamp only verified account ownership and known provider IDs; no IO
    # or provider financial operation runs in this transaction.
    async with session_factory() as session, session.begin():
        user = await UserRepository(session).get_by_user_id(user_id, lock=True)
        if user is None or user.status == "blocked":
            return
        rows = list((await session.execute(select(LavaInvoice).where(
            legacy_android_collision_clause(user_id, marked=False),
            func.length(LavaInvoice.contract_id) == 36
        ).order_by(LavaInvoice.id).with_for_update())).scalars())
        known = [row for row in rows if is_uuid(row.contract_id)]
        if len(known) < 2 or not any(row.source in {"pwa", "miniapp"} for row in known):
            return
        requested_at = _now()
        for row in known:
            if row.android_reconcile_requested_at is None:
                row.android_reconcile_requested_at = requested_at


async def legacy_android_pending_count(session, user_id: int) -> int:
    return int(await session.scalar(select(func.count(LavaInvoice.id)).where(
        legacy_android_collision_clause(user_id))) or 0)


async def linked_provider_completed_pending(session, user_id: int) -> bool:
    return bool(await session.scalar(select(LavaInvoice.id).where(
        recovery_related_member_clause(user_id), android_unresolved_first_clause(user_id),
        LavaInvoice.provider_completed_at.is_not(None)).limit(1)))


async def android_unresolved_first(session, user_id: int):
    return (await session.execute(select(LavaInvoice).where(
        android_unresolved_first_clause(user_id)
    ).order_by(LavaInvoice.id.desc()).limit(1))).scalar_one_or_none()


async def android_recovery_allowed(session, row: LavaInvoice | None, *, now=None) -> bool:
    if row is None or row.kind != "first" or row.recovery_parent_id is not None:
        return False
    if (row.status not in ledger.APPLICABLE_STATUSES or row.review_reason in ANDROID_TERMINAL_REASONS
            or row.provider_failed_at is not None or row.provider_completed_at is not None
            or not is_uuid(row.contract_id)):
        return False
    created = row.created_at if row.created_at.tzinfo else row.created_at.replace(tzinfo=timezone.utc)
    if (now or _now()) - created < timedelta(seconds=ANDROID_RECOVERY_SECONDS):
        return False
    if await session.scalar(select(LavaInvoice.id).where(LavaInvoice.recovery_parent_id == row.id).limit(1)):
        return False
    count = await session.scalar(select(func.count(LavaInvoice.id)).where(android_unresolved_first_clause(row.user_id)))
    if count != 1:
        return False
    user = await UserRepository(session).get_by_user_id(row.user_id)
    if user is None or user.status == "blocked" or await PaymentRepository(session).get_latest_pending_by_user(user):
        return False
    if await session.scalar(select(LavaInvoice.id).where(or_(
            _active_subscription_clause(row.user_id),
            and_(LavaInvoice.user_id == row.user_id, LavaInvoice.status == "chargeback_open"))).limit(1)):
        return False
    return True


class LavaCheckoutService:
    def __init__(self, runtime: events.LavaRuntime):
        self.runtime = runtime
        self.settings = runtime.settings

    async def _blocked_reason(self, session, user) -> str | None:
        if await PaymentRepository(session).get_latest_pending_by_user(user):
            return "payment_pending"
        open_chargeback = await session.scalar(select(func.count(LavaInvoice.id)).where(
            LavaInvoice.user_id == user.id, LavaInvoice.status == "chargeback_open"))
        if open_chargeback:
            return "chargeback_open"
        active = await session.scalar(select(func.count(LavaInvoice.id)).where(
            _active_subscription_clause(user.id)))
        if active:
            return "subscription_active"
        return None

    async def _subscription(self, session, user, *, android: bool = False) -> dict | None:
        active_count = 0
        recovery_member = await session.scalar(select(LavaInvoice.id).where(
            recovery_related_member_clause(user.id),
            LavaInvoice.status.in_(ledger.GRANTED_STATUSES)).limit(1))
        if android or recovery_member:
            active_count = await session.scalar(select(func.count(LavaInvoice.id)).where(
                _active_subscription_clause(user.id)))
        row = (await session.execute(select(LavaInvoice).where(
            LavaInvoice.user_id == user.id, LavaInvoice.kind.in_(("first", "external")),
            LavaInvoice.status.in_(ledger.GRANTED_STATUSES),
            *([_active_subscription_clause(user.id)] if active_count else []),
        ).order_by(LavaInvoice.paid_at.desc()).limit(1))).scalar_one_or_none()
        if row is None:
            return None
        status = row.subscription_status or "active"
        # Keep management available for active renewals, but let a learner
        # buy again once the cancelled subscription's paid access has ended.
        if status == "cancelled" and not UserAccessStateService.is_paid(user, now=_now()):
            return None
        result = {
            "plan_type": row.plan_type,
            "status": status,
            "auto_renew": status == "active",
            "pro_until": _iso(getattr(user, "end_date", None)),
        }
        # Linked recovery accounts may have paid on either client and in
        # either order. Publish only counts, never provider/payer identities.
        # Ordinary web subscriptions retain their original response shape.
        if android or recovery_member:
            result["active_count"] = active_count
        if recovery_member:
            result["has_paid_access"] = UserAccessStateService.is_paid(user, now=_now())
            pending_count, charged_ungranted = (await session.execute(select(
                func.count(LavaInvoice.id), func.count(LavaInvoice.provider_completed_at)).where(
                    recovery_related_member_clause(user.id), android_unresolved_first_clause(user.id)))).one()
            result["recovery_pending_count"] = pending_count
            result["recovery_needs_review"] = bool(charged_ungranted)
        return result

    async def _buyer_email(self, session, user_id: int) -> str | None:
        previous = await session.scalar(select(LavaInvoice.buyer_email).where(
            LavaInvoice.user_id == user_id, LavaInvoice.payment_id.is_not(None),
            LavaInvoice.buyer_email.is_not(None),
        ).order_by(LavaInvoice.paid_at.desc().nulls_last(), LavaInvoice.id.desc()).limit(1))
        if email := normalize_email(previous):
            return email
        # The canonical owner is already verified. The linked Google address
        # supplies receipt delivery only and never identifies a payer.
        google_email = await session.scalar(select(UserIdentity.email_display).where(
            UserIdentity.user_id == user_id, UserIdentity.provider == "google",
            UserIdentity.email_verified.is_(True),
        ))
        return normalize_email(google_email)

    async def resolve_discount(self, session, user, config: LavaConfig, *, plan_type: str,
                               mode: str | None, campaign_id: int | None = None,
                               feedback_id: int | None = None, source: str | None = None) -> LavaDiscount | None:
        """The same server-owned discount rules as the manual checkout, but a
        discount reaches lava only through an admin-mapped promo code."""
        if not config.promo_codes:
            return None
        from app.services.discount_service import checkout_client_for_source
        client = checkout_client_for_source(source)
        service = DiscountService(session)
        mode = mode or "subscription"
        if mode == "exit_discount":
            # Never trust the client mode alone. A per-account accepted,
            # unexpired PWA offer and an actual provider promo are mandatory.
            from app.services.pwa_exit_offer_service import PwaExitOfferService, EXIT_PERCENT
            if not await PwaExitOfferService(session, self.settings).active(user):
                return None
            choice = await service.get_best_discount(
                user=user, plan_type=plan_type, payment_method=LAVA_PAYMENT_METHOD,
                include_admin_campaigns=True, client=client,
            )
            if choice.percent > EXIT_PERCENT and config.promo_code(choice.source, choice.percent):
                return LavaDiscount(
                    source=choice.source, percent=int(choice.percent),
                    campaign_id=choice.campaign_id,
                    promo_code=config.promo_code(choice.source, choice.percent),
                )
            promo = config.promo_code("exit_offer", EXIT_PERCENT)
            return LavaDiscount(
                source="exit_offer", percent=EXIT_PERCENT, campaign_id=None, promo_code=promo
            ) if promo else None
        if mode == "admin_discount":
            choice = (await service.get_campaign_discount(
                campaign_id=campaign_id, user=user, plan_type=plan_type, payment_method=LAVA_PAYMENT_METHOD,
                client=client)
                if campaign_id else await service.get_best_admin_discount(
                    user=user, plan_type=plan_type, payment_method=LAVA_PAYMENT_METHOD, client=client))
        elif mode == "feedback_discount":
            choice = await service.get_feedback_price_discount(user=user, feedback_id=feedback_id)
        else:
            choice = await service.get_best_discount(user=user, plan_type=plan_type,
                                                     payment_method=LAVA_PAYMENT_METHOD,
                                                     include_admin_campaigns=True, client=client)
        if not choice or choice.percent <= 0:
            return None
        code = config.promo_code(choice.source, choice.percent)
        if not code:
            return None
        return LavaDiscount(source=choice.source, percent=int(choice.percent),
                            campaign_id=choice.campaign_id, promo_code=code)

    async def overview_block(self, session_factory, user, *, supports_lava: bool, context_mode: str | None = None,
                             campaign_id: int | None = None, feedback_id: int | None = None,
                             source: str = "miniapp") -> dict | None:
        # Own the SQL scope: catalog IO must never retain a caller's transaction.
        async with session_factory() as session:
            current = await UserRepository(session).get_by_user_id(user.id)
            if current is None or current.status == "blocked":
                return None
            config = await LavaConfigService(session).load()
            block = await self._overview_state(session, current, config, supports_lava=supports_lava,
                context_mode=context_mode, campaign_id=campaign_id, feedback_id=feedback_id, source=source)
        if block is None or block["mode"] == "manual_only":
            return block
        if block["blocked_reason"]:
            return {**block, "plans": []}
        try:
            # Shown prices only: start() below reads a fresh catalog for the invoice.
            products = await self.runtime.products(allow_stale=True)
        except LavaError as exc:
            logger.warning("lava catalog unavailable: code=%s status=%s", exc.code, exc.http_status)
            self._report_catalog_failure(source, overview=True)
            return {**block, "plans": [], "plans_by_currency": {}}
        from app.services.lava.preflight import find_offer
        prices = {}
        for template in block["plans"]:
            term = config.terms[template["plan_type"]]
            product, offer = find_offer(products, term.offer_id)
            if offer is None or product.product_type != "SUBSCRIPTION":
                continue
            for currency in config.enabled_currencies:
                price = offer.price_for(currency, term.periodicity)
                if price is None or price.amount <= 0:
                    continue
                row = {**template, "currency": currency, "amount": str(price.amount)}
                if template.get("discount_percent"):
                    row["base_amount"] = row["amount"]
                    row["amount"] = str(discounted(price.amount, template["discount_percent"]))
                prices.setdefault(currency, []).append(row)
        return {**block, "plans": prices.get(config.currency, []), "plans_by_currency": prices}

    async def _overview_state(self, session, user, config: LavaConfig, *, supports_lava: bool,
                              context_mode: str | None, campaign_id: int | None,
                              feedback_id: int | None, source: str | None = None) -> dict | None:
        mode = effective_mode(config, self.settings, client_supports_lava=supports_lava)
        discount_flow = (context_mode or "subscription") in DISCOUNT_MODES
        subscription = await self._subscription(session, user, android=source == "android") if supports_lava and not discount_flow else None
        plans = []
        if mode != "manual_only":
            for term in config.sellable_terms():
                row = {"plan_type": term.plan_type, "months": term.months, "days": term.days}
                discount = await self.resolve_discount(session, user, config, plan_type=term.plan_type,
                    mode=context_mode, campaign_id=campaign_id, feedback_id=feedback_id, source=source)
                if discount is not None:
                    row["discount_percent"] = discount.percent
                elif discount_flow:
                    continue
                plans.append(row)
            if discount_flow and not plans:
                return None
        if mode == "manual_only" and subscription is None:
            return None
        blocked_reason = await self._blocked_reason(session, user)
        if not blocked_reason and source in {"pwa", "miniapp"}:
            # The linked-pair-only start guard already prevents an unrelated
            # third checkout while another authorized attempt is unresolved.
            # Show the same reason in fresh web overviews, without altering
            # normal one-payment behavior or hiding paid subscription state.
            if await session.scalar(select(LavaInvoice.id).where(
                    recovery_related_member_clause(user.id),
                    android_unresolved_first_clause(user.id)).limit(1)):
                blocked_reason = "checkout_in_progress"
        email = await self._buyer_email(session, user.id) if plans and not blocked_reason else None
        return {"mode": mode, "currency": config.currency, "plans": plans,
                "blocked_reason": blocked_reason, "subscription": subscription, "email": email}

    @staticmethod
    def _report_catalog_failure(source: str, *, overview: bool = False) -> None:
        from app.services.monitoring.backend import report_server_failure
        from app.services.monitoring.catalog import ROUTE_MAP
        routes = {
            "pwa": "/api/v3/pwa/subscription/overview" if overview else "/api/v3/pwa/subscription/lava/start",
            "android": "/api/v3/android/subscription/lava/overview" if overview else "/api/v3/android/subscription/lava/start",
            "miniapp": "/api/subscription-miniapp/overview" if overview else "/api/subscription-miniapp/lava/start",
        }
        route = routes.get(source)
        if route in ROUTE_MAP:
            feature, site = ROUTE_MAP[route]
            report_server_failure(feature, "provider_failed", site)

    async def reconcile_android_first(self, session_factory, user_id: int) -> None:
        # Outside of the locked reservation transaction, authenticate GETs
        # against our recorded contracts. The second locked fence below is
        # essential: another start may reserve while the GET is in flight.
        async with session_factory() as session:
            ids = list((await session.execute(select(LavaInvoice.id).where(
                android_unresolved_first_clause(user_id),
                ~LavaInvoice.contract_id.like(f"{LOCAL_CONTRACT_PREFIX}%"),
            ).order_by(LavaInvoice.id.desc()).limit(6))).scalars())
        for checkout_id in ids:
            await self.status(session_factory, user_id=user_id, checkout_id=checkout_id,
                              android_recovery=True)

    async def start(self, session_factory, *, user_id: int, plan_type: str, email: str,
                    source: str, language: str | None, supports_lava: bool = True,
                    context_mode: str | None = None, campaign_id: int | None = None,
                    feedback_id: int | None = None,
                    analytics_attempt_id: str | None = None,
                    analytics_source: str | None = None,
                    pwa_inline_return: bool = False, currency: str | None = None,
                    recovery_checkout_id: int | None = None, confirm_new_payment: bool = False) -> dict:
        if (bool(recovery_checkout_id) != confirm_new_payment or
                (recovery_checkout_id is not None and source != "android")):
            raise LavaCheckoutError("invalid_request", 422)
        if source not in LAVA_SOURCES:
            raise LavaCheckoutError("invalid_source", 400)
        if (context_mode or "") not in CHECKOUT_CONTEXT_MODES:
            raise LavaCheckoutError("invalid_request", 400)
        if context_mode == "exit_discount" and source not in {"pwa", "android", "miniapp"}:
            raise LavaCheckoutError("invalid_request", 400)
        buyer_email = normalize_email(email)
        if buyer_email is None:
            raise LavaCheckoutError("invalid_email", 400)
        if source == "android":
            async with session_factory() as session:
                config = await LavaConfigService(session).load()
            if effective_mode(config, self.settings, client_supports_lava=supports_lava) == "manual_only":
                raise LavaCheckoutError("lava_unavailable")
            if recovery_checkout_id:
                # Verify ownership and make a fresh provider observation for
                # the exact checkout explicitly confirmed by the learner.
                async with session_factory() as session:
                    origin = await session.get(LavaInvoice, recovery_checkout_id)
                    if origin is None or origin.user_id != user_id or origin.kind != "first":
                        raise LavaCheckoutError("checkout_not_found", 404)
                    if not is_uuid(origin.contract_id):
                        raise LavaCheckoutError("checkout_needs_review")
                    if origin.status in ledger.GRANTED_STATUSES:
                        raise LavaCheckoutError("subscription_active")
                    if origin.provider_completed_at is not None:
                        raise LavaCheckoutError("checkout_needs_review")
                    if origin.recovery_parent_id is not None or await session.scalar(select(LavaInvoice.id).where(
                            LavaInvoice.recovery_parent_id == origin.id).limit(1)):
                        raise LavaCheckoutError("recovery_not_available")
                    if origin.status in ledger.APPLICABLE_STATUSES and origin.provider_failed_at is None:
                        created = origin.created_at if origin.created_at.tzinfo else origin.created_at.replace(tzinfo=timezone.utc)
                        if _now()-created < timedelta(seconds=ANDROID_RECOVERY_SECONDS):
                            raise LavaCheckoutError("recovery_not_available")
                await self.status(session_factory, user_id=user_id, checkout_id=recovery_checkout_id,
                                  android_recovery=True, force_recheck=True)
            else:
                await self.reconcile_android_first(session_factory, user_id)
        now = _now()
        reservation = f"{LOCAL_CONTRACT_PREFIX}{uuid.uuid4().hex[:29]}"
        async with session_factory() as session:
            async with session.begin():
                user = await UserRepository(session).get_by_user_id(user_id, lock=True)
                if user is None or user.status == "blocked":
                    raise LavaCheckoutError("user_not_found", 404)
                config = await LavaConfigService(session).load()
                if effective_mode(config, self.settings, client_supports_lava=supports_lava) == "manual_only":
                    raise LavaCheckoutError("lava_unavailable")
                term = config.terms.get(plan_type)
                if term is None or not term.sellable:
                    raise LavaCheckoutError("plan_unavailable")
                # Legacy callers omit currency and keep the old configured default.
                selected_currency = config.currency if currency is None else currency
                if selected_currency not in config.enabled_currencies:
                    raise LavaCheckoutError("plan_unavailable")
                reason = await self._blocked_reason(session, user)
                if reason:
                    raise LavaCheckoutError(reason)
                recovery_parent = None
                if source != "android" and await session.scalar(select(LavaInvoice.id).where(
                        android_unresolved_first_clause(user.id), recovery_related_member_clause(user.id)).limit(1)):
                    # Only a live explicit Android recovery pair changes
                    # legacy entry behavior; normal unrelated starts untouched.
                    raise LavaCheckoutError("checkout_in_progress")
                if source == "android":
                    pending = await android_unresolved_first(session, user.id)
                    origin = await session.get(LavaInvoice, recovery_checkout_id) if recovery_checkout_id else None
                    if origin is not None:
                        # Re-read under the same canonical user lock used for
                        # reservation. An existing successor is never repeated
                        # (including after a lost HTTP response or terminal
                        # failure). A paid origin can never authorize another.
                        if origin.user_id != user.id or origin.kind != "first":
                            raise LavaCheckoutError("checkout_not_found", 404)
                        if not is_uuid(origin.contract_id):
                            raise LavaCheckoutError("checkout_needs_review")
                        if origin.recovery_parent_id is not None:
                            raise LavaCheckoutError("recovery_not_available")
                        if origin.status in ledger.GRANTED_STATUSES:
                            raise LavaCheckoutError("subscription_active")
                        if origin.provider_completed_at is not None:
                            raise LavaCheckoutError("checkout_needs_review")
                        if await session.scalar(select(LavaInvoice.id).where(
                                LavaInvoice.recovery_parent_id == origin.id).limit(1)):
                            raise LavaCheckoutError("recovery_not_available")
                        if pending is not None:
                            if pending.id != origin.id or not await android_recovery_allowed(session, origin, now=now):
                                raise LavaCheckoutError("recovery_not_available")
                        else:
                            # Explicit consent was for an old attempt, not an
                            # arbitrary payment or a retry against a paid one.
                            if origin.status not in ledger.APPLICABLE_STATUSES:
                                raise LavaCheckoutError("recovery_not_available")
                        recovery_parent = origin.id
                    elif pending:
                        uncertain = pending.review_reason == "create_uncertain" or (
                            pending.contract_id.startswith(LOCAL_CONTRACT_PREFIX)
                            and now - (pending.created_at if pending.created_at.tzinfo else
                                       pending.created_at.replace(tzinfo=timezone.utc))
                            > timedelta(seconds=RESERVATION_SECONDS))
                        raise LavaCheckoutError("checkout_needs_review" if uncertain else "checkout_in_progress")
                in_flight = await session.scalar(select(func.count(LavaInvoice.id)).where(
                    LavaInvoice.user_id == user.id, LavaInvoice.status == "created",
                    LavaInvoice.contract_id.like(f"{LOCAL_CONTRACT_PREFIX}%"),
                    LavaInvoice.created_at > now - timedelta(seconds=RESERVATION_SECONDS)))
                if in_flight:
                    raise LavaCheckoutError("checkout_in_progress")
                recent = await session.scalar(select(func.count(LavaInvoice.id)).where(
                    LavaInvoice.user_id == user.id, LavaInvoice.kind == "first",
                    LavaInvoice.created_at > now - timedelta(hours=1)))
                if recent >= STARTS_PER_HOUR:
                    raise LavaCheckoutError("too_many_attempts", 429)
                discount = await self.resolve_discount(session, user, config, plan_type=plan_type,
                                                       mode=context_mode, campaign_id=campaign_id,
                                                       feedback_id=feedback_id, source=source)
                if (context_mode or "subscription") in DISCOUNT_MODES and discount is None:
                    # A discount link must never silently become a full price.
                    raise LavaCheckoutError("discount_unavailable")
                row = LavaInvoice(
                    contract_id=reservation, kind="first", user_id=user.id, plan_type=plan_type,
                    offer_id=term.offer_id, periodicity=term.periodicity, currency=selected_currency,
                    expected_amount=None,
                    buyer_email=buyer_email, source=source, recovery_parent_id=recovery_parent,
                    pwa_inline_attempt_id=(analytics_attempt_id if source == "pwa" else None),
                    pwa_inline_source=(analytics_source if source == "pwa" else None),
                    android_inline_attempt_id=(analytics_attempt_id if source == "android" else None),
                    android_inline_source=(analytics_source if source == "android" else None),
                    promo_code=discount.promo_code if discount else None,
                    discount_source=discount.source if discount else None,
                    discount_percent=discount.percent if discount else None,
                    discount_campaign_id=discount.campaign_id if discount else None,
                    status="created", review_reason="reserving", created_at=now, updated_at=now,
                )
                session.add(row)
                await session.flush()
                reserved_id = row.id
                offer_id, periodicity, currency = term.offer_id, term.periodicity, selected_currency
                promo_code = discount.promo_code if discount else None
                discount_percent = discount.percent if discount else 0
        try:
            from app.services.lava.preflight import find_offer
            products = await self.runtime.products()
            product, offer = find_offer(products, offer_id)
            price = offer.price_for(currency, periodicity) if offer is not None and product.product_type == "SUBSCRIPTION" else None
            if price is None or price.amount <= 0:
                raise LavaCheckoutError("plan_unavailable")
        except (LavaError, LavaCheckoutError) as exc:
            async with session_factory() as session, session.begin():
                # Serialize releasing the one recovery slot with every new
                # reservation for this accountable user (same lock order).
                if recovery_parent is not None:
                    await UserRepository(session).get_by_user_id(user_id, lock=True)
                row = await session.get(LavaInvoice, reserved_id, with_for_update=True)
                if (row is not None and row.user_id == user_id
                        and row.contract_id == reservation and row.status == "created"
                        and row.review_reason == "reserving" and row.expected_amount is None):
                    row.status = "failed"
                    row.review_reason = "catalog_unavailable" if isinstance(exc, LavaError) else "catalog_price_unavailable"
                    if (source == "android" and recovery_parent is not None
                            and row.recovery_parent_id == recovery_parent
                            and row.recovery_preflight_parent_id is None
                            and row.contract_id.startswith(LOCAL_CONTRACT_PREFIX)):
                        # This exact code path has not reached expected-amount
                        # persistence or provider POST. Keep the failed row's
                        # consent ancestry, but let the learner explicitly try
                        # again once the catalog is back. Never do this from
                        # the later POST exception/uncertain paths.
                        row.recovery_preflight_parent_id = recovery_parent
                        row.recovery_parent_id = None
            if isinstance(exc, LavaError):
                logger.warning("lava catalog unavailable: code=%s status=%s", exc.code, exc.http_status)
                self._report_catalog_failure(source)
                raise LavaCheckoutError("provider_unavailable", 503) from None
            raise
        abort_recovery = None
        async with session_factory() as session, session.begin():
            if recovery_parent is not None:
                await UserRepository(session).get_by_user_id(user_id, lock=True)
                origin = await session.get(LavaInvoice, recovery_parent)
                if origin is not None:
                    if origin.status in ledger.GRANTED_STATUSES:
                        abort_recovery = "subscription_active"
                    elif origin.provider_completed_at is not None:
                        abort_recovery = "checkout_needs_review"
            row = await session.get(LavaInvoice, reserved_id, with_for_update=True)
            if row is None:
                raise LavaCheckoutError("user_not_found", 404)
            if row.status != "created" or row.contract_id != reservation:
                raise LavaCheckoutError("checkout_in_progress")
            if abort_recovery:
                row.status = "failed"
                row.review_reason = "create_rejected"
            else:
                row.expected_amount = discounted(price.amount, discount_percent) if discount_percent else price.amount
        if abort_recovery:
            raise LavaCheckoutError(abort_recovery)
        if pwa_inline_return and source == "pwa":
            # The PWA paywall navigates to the provider in the same window, so
            # the provider must bring the learner back into the app. The
            # outcome hint is UI-only; access still comes from the webhook.
            success_url = self._return_url(language, pwa_checkout_id=reserved_id, outcome="success")
            failure_url = self._return_url(language, pwa_checkout_id=reserved_id, outcome="fail")
            cancel_url = self._return_url(language, pwa_checkout_id=reserved_id, outcome="cancel")
        else:
            success_url = failure_url = cancel_url = self._return_url(language)
        try:
            created = await self.runtime.client().create_invoice(
                email=buyer_email, offer_id=offer_id, currency=currency, periodicity=periodicity,
                buyer_language=BUYER_LANGUAGE, promo_code=promo_code,
                success_url=success_url, failure_url=failure_url, cancel_url=cancel_url,
            )
        except LavaError as exc:
            if source == "android" and (exc.code == "invalid_json" or exc.http_status == 408):
                # A successful HTTP exchange with unusable JSON, or request
                # timeout, does not prove the provider rejected the invoice.
                exc.uncertain = True
            # Keep the upstream failure diagnosable without logging email,
            # API keys, provider response bodies, or buyer/invoice identifiers.
            logger.warning(
                "lava invoice create failed: code=%s upstream_status=%s uncertain=%s",
                exc.code, exc.http_status, exc.uncertain,
            )
            async with session_factory() as session, session.begin():
                row = await session.get(LavaInvoice, reserved_id, with_for_update=True)
                row.status = "failed"
                row.review_reason = "create_uncertain" if exc.uncertain else "create_rejected"
            if source == "pwa":
                # The generic middleware deliberately ignores 503 responses.
                # Report actual provider failures only, never local validation
                # or region selection. Keep the existing ledger alerts below.
                from app.services.monitoring.backend import report_server_failure
                report_server_failure("pwa_pro_checkout", "provider_failed", "v3_pwa_subscription_lava_start")
            if exc.uncertain:
                await self.runtime.notifier.admin_alert("needs_review", invoice_id=reserved_id,
                                                        detail="invoice create uncertain")
            elif promo_code:
                # Most likely an unknown/expired promo code in the lava cabinet.
                await self.runtime.notifier.admin_alert("promo_rejected", invoice_id=reserved_id,
                                                        detail=promo_code, throttle_seconds=600)
            raise LavaCheckoutError("provider_unavailable", 503) from None
        async with session_factory() as session, session.begin():
            row = await session.get(LavaInvoice, reserved_id, with_for_update=True)
            row.contract_id = created.contract_id
            row.review_reason = None
            if created.amount is not None and created.currency == currency:
                row.expected_amount = created.amount
        return {"ok": True, "checkout_id": reserved_id, "payment_url": created.payment_url,
                "amount": None if created.amount is None else str(created.amount),
                "currency": created.currency or currency}

    def _return_url(self, language: str | None, *, pwa_checkout_id: int | None = None,
                    outcome: str | None = None) -> str | None:
        lang = (language or "ru")[:2]
        lang = lang if lang in {"uz", "ru", "tj"} else "ru"
        try:
            from app.public_site.render import public_origin
            origin = public_origin(self.settings)
        except ValueError:
            return None
        if pwa_checkout_id is not None:
            # Fixed same-origin app path (no client-supplied redirect target).
            query = urlencode({"lang": lang, "pro_checkout": int(pwa_checkout_id),
                               "pro_return": outcome if outcome in {"success", "fail", "cancel"} else "cancel"})
            return origin + "/iphone-pwa/course?" + query
        return origin + f"/pay/lava/return?lang={lang}"

    async def status(self, session_factory, *, user_id: int, checkout_id: int,
                     android_recovery: bool = False, force_recheck: bool = False) -> dict:
        async with session_factory() as session:
            row = await session.get(LavaInvoice, checkout_id)
            if row is None or row.user_id != user_id:
                raise LavaCheckoutError("checkout_not_found", 404)
            contract_id, status, checked = row.contract_id, row.status, row.last_checked_at
            # A PWA/Telegram checkout that became an explicit Direct recovery
            # pair must keep the same authoritative pending/terminal semantics
            # on every owner-authenticated surface, not the legacy local TTL.
            linked = row.kind == "first" and (row.recovery_parent_id is not None or bool(await session.scalar(
                select(LavaInvoice.id).where(LavaInvoice.user_id == user_id,
                    LavaInvoice.recovery_parent_id == row.id).limit(1))))
            recovery_aware = android_recovery or linked or row.android_reconcile_requested_at is not None
            unresolved = recovery_aware and row.kind == "first" and status in ledger.APPLICABLE_STATUSES and (
                row.review_reason not in ANDROID_TERMINAL_REASONS and row.provider_failed_at is None)
        recheck = (
            ((unresolved or force_recheck and status in ledger.APPLICABLE_STATUSES)
             if recovery_aware and row.kind == "first" else status in ledger.APPLICABLE_STATUSES)
            and not contract_id.startswith(LOCAL_CONTRACT_PREFIX)
            and (force_recheck or checked is None or _now() - (checked if checked.tzinfo else checked.replace(tzinfo=timezone.utc))
                 > timedelta(seconds=STATUS_RECHECK_SECONDS))
        )
        if recheck:
            async with session_factory() as session, session.begin():
                locked = await session.get(LavaInvoice, checkout_id, with_for_update=True)
                locked.last_checked_at = _now()
            result, _, _ = await events.verify_and_apply(self.runtime, contract_id, android_recovery=recovery_aware)
            logger.info("lava.top status recheck for checkout %s: %s", checkout_id, result)
        async with session_factory() as session:
            row = await session.get(LavaInvoice, checkout_id)
            user = await UserRepository(session).get_by_user_id(user_id)
            public = {"paid": "paid", "chargeback_won": "paid", "failed": "failed", "expired": "failed"}
            state = public.get(row.status, "pending" if row.status == "created" else row.status)
            if recovery_aware and row.kind == "first" and row.status in ledger.APPLICABLE_STATUSES:
                if row.review_reason not in ANDROID_TERMINAL_REASONS and row.provider_failed_at is None:
                    state = "pending"
            result = {"ok": True, "checkout_id": checkout_id, "status": state,
                      "plan_type": row.plan_type,
                      "pro_until": _iso(getattr(user, "end_date", None)) if (row.status == "paid" or (recovery_aware and row.status == "chargeback_won")) else None}
            if android_recovery:
                result["recovery_allowed"] = await android_recovery_allowed(session, row)
                if state == "pending" and (not is_uuid(row.contract_id)
                                           or row.provider_completed_at is not None):
                    result["blocked_reason"] = "checkout_needs_review"
            return result

    async def cancel(self, session_factory, *, user_id: int, android: bool = False) -> dict:
        async with session_factory() as session:
            # Recovery can create two recurring subscriptions. Without a
            # contract-specific choice, do not cancel an arbitrary one.
            linked_active = await session.scalar(select(LavaInvoice.id).where(
                recovery_related_member_clause(user_id), _active_subscription_clause(user_id)).limit(1))
            if linked_active and await session.scalar(select(func.count(LavaInvoice.id)).where(
                    _active_subscription_clause(user_id))) > 1:
                raise LavaCheckoutError("multiple_active_subscriptions")
            if await linked_provider_completed_pending(session, user_id):
                # A linked contract is already provider-confirmed charged,
                # but local grant/review is unresolved. Do not imply one
                # unambiguous recurring contract or offer a generic cancel.
                raise LavaCheckoutError("checkout_needs_review")
            row = (await session.execute(select(LavaInvoice).where(
                _active_subscription_clause(user_id)).order_by(LavaInvoice.paid_at.desc()).limit(1)
            )).scalar_one_or_none()
            if row is None:
                raise LavaCheckoutError("subscription_not_found", 404)
            contract_id, email = row.contract_id, row.buyer_email
        if not email:
            raise LavaCheckoutError("subscription_email_missing", 409)
        try:
            await self.runtime.client().cancel_subscription(parent_contract_id=contract_id, email=email)
        except LavaError as exc:
            if exc.http_status == 404:
                # lava no longer has an active subscription: record cancellation.
                pass
            elif exc.uncertain:
                return {"ok": False, "error": "cancel_uncertain"}
            else:
                raise LavaCheckoutError("provider_unavailable", 503) from None
        row, _ = await ledger.mark_subscription(session_factory, contract_id, status="cancelled")
        async with session_factory() as session:
            user = await UserRepository(session).get_by_user_id(user_id)
            result = {"ok": True, "status": "cancelled", "pro_until": _iso(getattr(user, "end_date", None))}
            linked = await session.scalar(select(LavaInvoice.id).where(
                recovery_related_member_clause(user_id), _active_subscription_clause(user_id)).limit(1))
            completed_pending = await linked_provider_completed_pending(session, user_id)
            if android or linked or completed_pending:
                remaining = await session.scalar(select(func.count(LavaInvoice.id)).where(
                    _active_subscription_clause(user_id)))
                result["remaining_active_subscriptions"] = remaining
                if completed_pending:
                    # A different linked provider charge was confirmed
                    # during cancellation, even though its grant is pending.
                    # Refuse "all cancelled"; allow fresh overview/support.
                    result.update(ok=False, error="checkout_needs_review",
                                  status="active" if remaining else "pending")
                elif remaining:
                    result["status"] = "active"
                    if linked:
                        # The chosen contract was successfully cancelled,
                        # but a linked subscription became active concurrently.
                        result.update(ok=False, error="multiple_active_subscriptions")
            return result
