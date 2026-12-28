"""Advice of one Shop product at the end of a lesson, for a difficulty the learner really has.

``shop_recommendation_policy`` holds the owner's rules and the pauses; ``shop_scenes``
draws the product's own screen. This module brings the facts: what the learner keeps
getting wrong, which product on sale answers it, and what was shown before on any
device. Nothing is asked of the Shop or of an AI here, and every doubt means no card.
Plan: ``openspec/changes/one-ad-order``.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select

from app.db.models.course_ad import CourseAdView
from app.db.models.course_mistake_target import CourseMistakeTarget
from app.services import shop_scenes
from app.services.account_identity import actual_telegram_id, owner_clause
from app.services.course_mistake_target_store import _loads, aware
from app.services.entitlements.state import EntitlementState, resolve_state
from app.services.limit_restore import MISTAKE_DAYS, SKILLS_OF, UTC_5, _setting, fit, phone_place
from app.services.shop_catalog_snapshot import load_snapshot
from app.services.shop_p7 import p7_config
from app.services.shop_recommendation_policy import (
    LIMITS,
    SHOP_RECOMMENDATION_POLICY_KEY,
    ShopRecommendationPolicy,
    decide,
    product_page,
    product_button,
)
from app.services.shop_scenes import Facts, Loaded

logger = logging.getLogger(__name__)

#: One mistake proves nothing: this many things of one skill, met on this many different days.
REPEATED_THINGS, REPEATED_DAYS = 3, 2
#: The same card asked for again, by a retry or a second tap, is one view.
SAME_VIEW = timedelta(minutes=10)
_MEANING_ENDS = re.compile(r"[;,/(（；，]")
MAX_MEANING, MAX_WORD = 18, 4


def learner_place(request, settings_obj, user, *, now: datetime | None = None) -> str | None:
    """Every sign of the country the product already holds (owner, 2026-12-28), the surest first.

    The trusted header, then the phone's own zone. A bare UTC+5 is shared with Uzbekistan, so there the
    interface language or prices chosen in somoni decide; the chosen somoni also speak for an unknown zone.
    """
    place = phone_place(request, settings_obj, now=now)
    tajik = getattr(user, "language", None) == "tj"
    somoni = getattr(user, "subscription_currency", None) == "TJS"
    if place == UTC_5:
        return "TJ" if tajik or somoni else None
    return place or ("TJ" if somoni else None)


@dataclass(frozen=True)
class Difficulty:
    skill: str
    facts: Facts


def _meaning(payload: dict, language: str) -> str:
    text = str((payload.get("meaning") or payload.get("translation") or {}).get(language) or "")
    return _MEANING_ENDS.split(text, maxsplit=1)[0].strip()


def _facts(rows: list[CourseMistakeTarget], language: str) -> Facts:
    """The worst first: one character that can be written, and up to three short words with their meaning."""
    single = next((row for row in rows if len(row.zh) == 1 and shop_scenes.strokes_of(row.zh)), None)
    words = []
    for row in rows:
        payload = _loads(row.payload_json)
        pinyin, meaning = str(payload.get("pinyin") or "").strip(), _meaning(payload, language)
        if row.kind == "word" and 1 <= len(row.zh) <= MAX_WORD and pinyin and 0 < len(meaning) <= MAX_MEANING:
            words.append((row.zh, pinyin, meaning))
    return Facts(char=single.zh if single else "", count=int(single.wrong_count) if single else 0,
                 words=tuple(words[:3]))


async def difficulties(session, user, *, language: str, now: datetime,
                       least: tuple[int, int] = (REPEATED_THINGS, REPEATED_DAYS)) -> list[Difficulty]:
    """The learner's repeated, still open difficulties, the largest first. ``least``: things, days."""
    rows = (await session.scalars(select(CourseMistakeTarget).where(
        CourseMistakeTarget.user_id == user.id, CourseMistakeTarget.status == "active",
        CourseMistakeTarget.last_seen_at >= now - timedelta(days=MISTAKE_DAYS),
    ).order_by(CourseMistakeTarget.wrong_count.desc(), CourseMistakeTarget.last_seen_at.desc(),
               CourseMistakeTarget.id.desc()).limit(200))).all()
    by_category: dict[str, list[CourseMistakeTarget]] = defaultdict(list)
    for row in rows:
        by_category[row.category].append(row)
    found = []
    for category, kept in sorted(by_category.items(), key=lambda item: -len(item[1])):
        days = {aware(at).date() for row in kept for at in (row.first_seen_at, row.last_seen_at)}
        if len(kept) >= least[0] and len(days) >= least[1]:
            facts = _facts(kept, language)
            found += [Difficulty(skill, facts) for skill in SKILLS_OF.get(category, ())]
    return found


def price(minor: int) -> str:
    return str(minor // 100) if minor % 100 == 0 else f"{minor // 100},{minor % 100:02d}"


def on_trial(settings_obj, user) -> bool:
    """An account that looks at the screens after every lesson before learners see any (owner, 2026-12-28)."""
    listed = str(getattr(settings_obj, "SHOP_ADVICE_TRIAL_IDS", "") or "").replace(" ", "").split(",")
    return bool(getattr(user, "id", None)) and str(user.id) in listed


async def advise(session, user, settings_obj, *, language: str, place: str | None,
                 now: datetime | None = None) -> dict[str, Any] | None:
    """The one product this learner is advised now, with its screen, or None."""
    now, trial = now or datetime.now(timezone.utc), on_trial(settings_obj, user)
    bridge = p7_config(settings_obj)
    if bridge is None or (
            not trial and resolve_state(user, now=now) not in {EntitlementState.FREE, EntitlementState.EXPIRED}):
        return None
    policy = ShopRecommendationPolicy.from_raw(await _setting(session, SHOP_RECOMMENDATION_POLICY_KEY))
    policy = replace(policy, enabled=policy.enabled or trial)
    if not policy.enabled:
        return None
    needs = await difficulties(session, user, language=language, now=now, **({"least": (1, 1)} if trial else {}))
    if not needs:
        return None
    snapshot = await load_snapshot(session)
    if snapshot is None:
        return None
    # Only goods whose button opens their own seller: LakLak's page at LakLak, the Shop's in the Shop.
    pages = {(offer.source, offer.product_ref): page for offer in snapshot.offers
             if (page := product_page(offer, shop_origin=bridge.shop_origin))}
    snapshot = replace(snapshot, offers=tuple(
        offer for offer in snapshot.offers if (offer.source, offer.product_ref) in pages))

    level = str(getattr(user, "level", None) or "hsk1").strip().lower().removeprefix("n")
    ready: dict[str, dict[str, Any]] = {}
    for need in needs:
        for offer in snapshot.offers:
            scene: Loaded | None = shop_scenes.of_product(offer.product_ref)
            if (offer.product_ref in ready or scene is None or scene.scene.skill != need.skill
                    or need.skill not in offer.tags or not fit(offer.tags, level=level, weak={need.skill})
                    or not offer.photo_url or not offer.price_tjs_minor or not offer.titles.get(language)):
                continue
            drawn = shop_scenes.ready(scene, need.facts, language=language)
            if drawn is not None:
                ready[offer.product_ref] = drawn
    if not ready:
        return None

    shown = (await session.execute(select(CourseAdView.offer_ref, func.max(CourseAdView.created_at)).where(
        owner_clause(CourseAdView, user), CourseAdView.offer_ref.is_not(None),
        CourseAdView.created_at >= now - timedelta(days=LIMITS["product_repeat_days"][1]),
    ).group_by(CourseAdView.offer_ref))).all()
    last = {} if trial else {ref.partition(":")[2]: aware(at) for ref, at in shown}
    decision = decide(
        policy, now=now, country="TJ" if trial else place, snapshot=snapshot, candidate_refs=list(ready),
        account_created_at=aware(getattr(user, "created_at", None)),
        last_account_shown_at=max(last.values(), default=None), product_last_shown=last)
    offer = decision.offer
    if not decision.show or offer is None or not offer.photo_url or not offer.price_tjs_minor:
        return None
    return {"ref": f"{offer.source}:{offer.product_ref}", "scene": ready[offer.product_ref],
            "title": offer.titles[language], "price": price(offer.price_tjs_minor), "photo_url": offer.photo_url,
            "link_url": pages[offer.source, offer.product_ref],
            "button": product_button(language), "preorder": offer.source == "china_preorder"}


def asker(session, settings_obj, user, request, *, language: str | None):
    """The question ``AdPlacementService.serve`` puts at the end of a lesson, or None for a client that
    cannot draw today's scenes: an older app gets an ordinary ad, and no card is counted for it."""
    try:
        draws = int(request.query_params.get("offers") or 0) >= shop_scenes.FORMAT
    except ValueError:
        draws = False
    if not draws:
        return None

    async def ask() -> dict[str, Any] | None:
        spoken = language if language in shop_scenes.LANGUAGES else "tj"
        return await advise(session, user, settings_obj, language=spoken,
                            place=learner_place(request, settings_obj, user))

    ask.trial = on_trial(settings_obj, user)
    return ask


async def record_shown(session, user, *, ref: str, placement: str, client: str, level: str | None,
                       lesson_order: int, now: datetime | None = None) -> int | None:
    """The card is on the screen: from here the pauses run. A repeated report is the same view."""
    now, (source, _, product) = now or datetime.now(timezone.utc), ref.partition(":")
    if source not in ("laklak", "china_preorder") or shop_scenes.of_product(product) is None:
        return None
    again = await session.scalar(select(CourseAdView.id).where(
        owner_clause(CourseAdView, user), CourseAdView.offer_ref == ref,
        CourseAdView.created_at >= now - SAME_VIEW).order_by(CourseAdView.id.desc()).limit(1))
    if again:
        return int(again)
    view = CourseAdView(
        user_id=getattr(user, "id", None), user_telegram_id=actual_telegram_id(user), offer_ref=ref,
        level=str(level or "hsk1")[:16], lesson_order=int(lesson_order or 0), placement=placement,
        client=client, created_at=now)
    session.add(view)
    await session.flush()
    return int(view.id)


async def record_answer(session, user, *, view_id: int, watched_seconds: int, action: str | None) -> bool:
    """How long it was read and whether the product was opened. An opening stays."""
    view = await session.scalar(select(CourseAdView).where(
        CourseAdView.id == view_id, owner_clause(CourseAdView, user), CourseAdView.offer_ref.is_not(None)))
    if view is None:
        return False
    view.watched_seconds = max(int(view.watched_seconds or 0), max(0, min(int(watched_seconds or 0), 3600)))
    view.completed = True
    if action == "link":
        view.action = action
    await session.flush()
    return True


async def report(session, user, payload: dict[str, Any], *, client: str) -> dict[str, Any] | None:
    """One report of a card from any transport; None when the report is of an ordinary ad.

    ``{"offer"}`` comes when the card is on the screen, ``{"view_id"}`` when the learner leaves it.
    """
    if payload.get("offer") is not None:
        ref = payload["offer"]
        view = await record_shown(
            session, user, ref=ref, placement="lesson_end", client=client, level=payload.get("level"),
            lesson_order=_whole(payload.get("lesson_order"), 10_000),
        ) if isinstance(ref, str) and len(ref) <= 80 else None
        return {"ok": True, "view_id": view} if view else {"ok": False, "error": "ad_not_found"}
    if payload.get("view_id") is not None:
        done = await record_answer(
            session, user, view_id=_whole(payload["view_id"], 2_147_483_647),
            watched_seconds=_whole(payload.get("watched_seconds"), 3600), action=payload.get("action"))
        return {"ok": True} if done else {"ok": False, "error": "ad_not_found"}
    return None


def _whole(value, most: int) -> int:
    try:
        return max(0, min(int(value or 0), most))
    except (TypeError, ValueError):
        return 0
