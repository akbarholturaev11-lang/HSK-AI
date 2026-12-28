"""Bounded, read-only aggregate for a verified new-learner acquisition cohort.

This module is internal. Its input must come from the product's authenticated
handoff, never query parameters, analytics payloads or a public endpoint.
No verified binding means no campaign outcome. No learner data is exported.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re

from sqlalchemy import and_, or_, select

from app.admin_api.pwa_analytics_course_platform import (
    ANDROID_LESSON_STARTED, COURSE_CLIENTS, client_tag, platform_use,
)
from app.admin_api.pwa_analytics_learning_loop_business import business_page
from app.db.models.course_miniapp_event import CourseMiniAppEvent as Event
from app.db.models.user import User


@dataclass(frozen=True)
class Acquisition:
    account: int
    redeemed_by: int
    platform: str
    at: datetime
    campaign: str
    source: str | None
    level: str
    # Verified server redemption, unambiguous attribution and a new account.
    verified: bool = False
    new_learner: bool = False

    @property
    def ab_enrolled_at(self):
        """Use the same seven-day payment window as the existing business reader."""
        return self.at


def _utc(at):
    return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)


def _time(at):
    return _utc(at).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _code(value):
    return (isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9-]{1,39}", value)
            and not re.search(r"[0-9]{6}", value))


async def campaign_outcomes(db, entries, *, start, end, as_of, coverage_since, revision):
    """One closed acquisition interval, one platform and one authorized source.

    No extrapolation from partial samples. D7 includes only accounts whose
    first verified platform use is at least 192 hours old.
    """
    if not entries or len(entries) > 100 or coverage_since is None:
        return None
    if not all(t.tzinfo for t in (start, end, as_of, coverage_since)):
        return None
    if not coverage_since <= start < end <= as_of or type(revision) is not int or revision < 1:
        return None
    first = entries[0]
    if (first.platform not in COURSE_CLIENTS or not _code(first.campaign)
            or first.level not in ("campaign", "profile", "post")
            or (first.source is not None if first.level == "campaign" else not _code(first.source))):
        return None
    members = {}
    for entry in entries:
        if (entry.verified is not True or entry.new_learner is not True
                or entry.account != entry.redeemed_by or not entry.at.tzinfo
                or not start <= entry.at < end
                or (entry.platform, entry.campaign, entry.level, entry.source)
                != (first.platform, first.campaign, first.level, first.source)):
            return None
        if members.setdefault(entry.account, entry) != entry:
            return None
    # Exclude old accounts, deleted owners and unlinked identities.
    owners = (await db.execute(select(User.id, User.created_at).where(User.id.in_(members.keys())))).all()
    if len(owners) != len(members) or any(
        created is None or not members[uid].at <= _utc(created) < members[uid].at + timedelta(days=1)
        for uid, created in owners
    ):
        return None
    platform = first.platform
    tagged = client_tag(platform)
    lesson = Event.event_name == ANDROID_LESSON_STARTED if platform == "android" else and_(
        Event.event_name == "lesson_started", tagged)
    test = and_(Event.event_name == "test_completed", tagged)
    use = platform_use(platform, coverage_since)
    events = (await db.execute(select(
        Event.user_id, Event.created_at, lesson.label("lesson"), test.label("test"), use.label("active")
    ).where(Event.user_id.in_(members.keys()), Event.created_at >= start, Event.created_at < as_of,
            or_(lesson, test, use)).order_by(Event.created_at, Event.id).limit(5001))).all()
    if len(events) > 5000:
        return None
    lessons, tests, anchors, returned = {}, set(), {}, set()
    for uid, raw_at, started, completed, active in events:
        at = _utc(raw_at)
        if at < members[uid].at:
            continue
        if at < members[uid].at + timedelta(days=7):
            if started:
                lessons.setdefault(uid, at)
            if completed and uid in lessons and at >= lessons[uid]:
                tests.add(uid)
        if active:
            anchor = anchors.setdefault(uid, at)
            if timedelta(days=7) <= at - anchor < timedelta(days=8):
                returned.add(uid)
    eligible = {uid for uid, at in anchors.items() if at + timedelta(days=8) <= as_of}
    mature = all(e.at + timedelta(days=7) <= as_of for e in members.values())
    paid = await business_page(db, list(members.items()), now=as_of) if mature else {}
    new_pro = renewals = 0
    trustworthy = mature
    for uid, facts in paid.items():
        if facts.get("unknown") or facts.get("orphan_grants"):
            trustworthy = False
        purchase = facts.get("first")
        renewals += facts.get("renewals", 0)
        if purchase:
            approved = _utc(purchase["approved"])
            if approved < members[uid].at:
                trustworthy = False
            elif approved < members[uid].at + timedelta(days=7):
                if any(facts.get(k) for k in ("refunded", "chargeback_open", "chargeback_lost")):
                    trustworthy = False
                else:
                    new_pro += 1
        elif facts.get("renewals"):
            trustworthy = False
    return {
        "version": 1, "revision": revision, "product": "hsk-ai", "complete": mature,
        "from": _time(start), "until": _time(end), "asOf": _time(as_of),
        "level": first.level, "campaign": first.campaign, "source": first.source,
        "counts": {
            "learners": len(members), "firstLesson": len(lessons) if mature else None,
            "testCompleted": len(tests) if mature else None,
            "d7Eligible": len(eligible), "d7": len(eligible & returned),
            "firstPro": new_pro if trustworthy else None,
            "renewals": renewals if mature else None,
        },
    }
