"""Durable, server-only start record for Mini App clients predating signed proofs.

Old cached clients call /api/v3/lesson/start but do not echo completion_proof.
The *server* records a successful access-gated start for both Free and Pro,
so those clients can finish without accepting an unauthorised completion.
Reuses the existing course_miniapp_events table; no migration or client update.

The same table keeps a second, separate record: the last start of a learner who has
finished nothing yet (openspec/changes/early-days-retention). It is no permission to
finish a lesson, no study and no lesson start in any report; it only tells the Smart
reminder and the course home that a first lesson was left, and when.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import logging

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db.models.course_miniapp_event import CourseMiniAppEvent
from app.db.models.course_miniapp_profile import CourseMiniAppProfile
from app.services.course_lesson_completion_proof import (
    PROOF_FUTURE_SKEW_SECONDS,
    PROOF_TTL_SECONDS,
)

# Never included in the allowlist for client-reported telemetry events.
AUTHORIZED_START_EVENT = "v3_lesson_authorized_start"

# One row for each account, renewed at every opening while nothing was finished. It is
# not in COURSE_MINIAPP_EVENT_NAMES, so no client can write it, and it has no session.
LEFT_START_EVENT = "first_lesson_last_start"
LEFT_START_KEY = "first-lesson-start"
# Starter 0 has no number in the course; the record keeps it as lesson 0.
STARTER_ORDER = 0
# What tells about learners who left before the switch was opened.
OLDER_START_EVENTS = (AUTHORIZED_START_EVENT, "android_lesson_started", "foundation_started")

logger = logging.getLogger(__name__)


def _dedupe_key(level: str, lesson_order: int) -> str:
    return f"v3-start:{level}:{int(lesson_order)}"


async def remember_authorized_lesson_start(
    session, *, user, level: str, lesson_order: int,
) -> None:
    """Persist only AFTER the start endpoint's identity, course and access gates."""
    key = _dedupe_key(level, lesson_order)
    started_at = datetime.now(timezone.utc)
    record = await session.scalar(
        select(CourseMiniAppEvent).where(
            CourseMiniAppEvent.user_id == user.id,
            CourseMiniAppEvent.event_name == AUTHORIZED_START_EVENT,
            CourseMiniAppEvent.dedupe_key == key,
        ).limit(1)
    )
    if record is not None:
        # A reopened lesson renews the legacy window without adding rows.
        record.created_at = started_at
        return
    session.add(CourseMiniAppEvent(
        user_id=user.id,
        telegram_id=user.telegram_id,
        event_name=AUTHORIZED_START_EVENT,
        source="course_v3_server",
        level=level,
        lesson_order=lesson_order,
        session_id="lesson-start",
        dedupe_key=key,
        created_at=started_at,
    ))


async def has_recent_authorized_lesson_start(
    session, *, user_id: int, level: str, lesson_order: int,
    now: datetime | None = None,
) -> bool:
    """Accept missing proofs from cached clients, never malformed supplied ones."""
    started_at = await session.scalar(
        select(CourseMiniAppEvent.created_at).where(
            CourseMiniAppEvent.user_id == int(user_id),
            CourseMiniAppEvent.event_name == AUTHORIZED_START_EVENT,
            CourseMiniAppEvent.dedupe_key == _dedupe_key(level, lesson_order),
            CourseMiniAppEvent.level == level,
            CourseMiniAppEvent.lesson_order == int(lesson_order),
        ).limit(1)
    )
    if not isinstance(started_at, datetime):
        return False
    if started_at.tzinfo is None:  # SQLite stores aware timestamps as naive.
        started_at = started_at.replace(tzinfo=timezone.utc)
    current = now or datetime.now(timezone.utc)
    age_seconds = (current - started_at).total_seconds()
    return -PROOF_FUTURE_SKEW_SECONDS <= age_seconds <= PROOF_TTL_SECONDS


# ---- the first lesson that was left (openspec/changes/early-days-retention) ----------

@dataclass(frozen=True)
class LessonStart:
    """The last time this learner opened a lesson or Starter 0."""
    at: datetime
    level: str
    lesson_order: int

    @property
    def starter(self) -> bool:
        return self.lesson_order == STARTER_ORDER


def return_open(settings_obj, user_id: int) -> bool:
    """Whether a left first lesson is spoken about at all; False is today's app."""
    if getattr(settings_obj, "COURSE_FIRST_LESSON_RETURN_ENABLED", False) is True:
        return True
    listed = str(getattr(settings_obj, "COURSE_FIRST_LESSON_RETURN_ALLOWLIST", "") or "")
    return str(int(user_id)) in listed.replace(" ", "").split(",")


def nothing_finished(profile) -> bool:
    """No XP and no day studied: the only learners this is about."""
    return not int(getattr(profile, "xp_total", 0) or 0) and getattr(profile, "last_activity_date", None) is None


async def has_finished_nothing(session, user_id: int) -> bool:
    """``nothing_finished`` read again from the database, never from a kept object."""
    row = (await session.execute(
        select(CourseMiniAppProfile.xp_total, CourseMiniAppProfile.last_activity_date)
        .where(CourseMiniAppProfile.user_id == int(user_id)).limit(1))).one_or_none()
    return row is None or nothing_finished(row)


async def remember_left_start(
    session, settings_obj, *, user_id: int, telegram_id: int | None, level: str, lesson_order: int,
) -> bool:
    """Renew the learner's last start. True when the caller has something to commit.

    Call it only AFTER the access checks of the opening. It never raises for the
    database's sake: a lesson opens whether or not this row could be kept.
    """
    if not return_open(settings_obj, user_id):
        return False
    started_at = datetime.now(timezone.utc)
    try:
        # A savepoint: two first openings at once meet at the unique key, and the
        # lesson's own transaction must survive that.
        async with session.begin_nested():
            if not await has_finished_nothing(session, user_id):
                return False
            record = await session.scalar(
                select(CourseMiniAppEvent).where(
                    CourseMiniAppEvent.user_id == int(user_id),
                    CourseMiniAppEvent.event_name == LEFT_START_EVENT,
                    CourseMiniAppEvent.dedupe_key == LEFT_START_KEY,
                ).limit(1)
            )
            if record is None:
                record = CourseMiniAppEvent(
                    user_id=int(user_id), telegram_id=telegram_id, event_name=LEFT_START_EVENT,
                    source="course_server", dedupe_key=LEFT_START_KEY)
                session.add(record)
            record.level, record.lesson_order, record.created_at = level, int(lesson_order), started_at
        return True
    except SQLAlchemyError as exc:  # The class only: the message carries the row's own values.
        logger.warning("The last start of a first lesson was not kept; error_type=%s", type(exc).__name__)
        return False


async def last_lesson_start(session, user_id: int) -> LessonStart | None:
    """The newest start this account has, on any client. One statement."""
    row = (await session.execute(
        select(CourseMiniAppEvent.event_name, CourseMiniAppEvent.level,
               CourseMiniAppEvent.lesson_order, CourseMiniAppEvent.created_at)
        .where(CourseMiniAppEvent.user_id == int(user_id),
               CourseMiniAppEvent.event_name.in_((LEFT_START_EVENT, *OLDER_START_EVENTS)))
        .order_by(CourseMiniAppEvent.created_at.desc(), CourseMiniAppEvent.id.desc()).limit(1)
    )).one_or_none()
    if row is None:
        return None
    at = row.created_at if row.created_at.tzinfo else row.created_at.replace(tzinfo=timezone.utc)
    order = STARTER_ORDER if row.event_name == "foundation_started" else int(row.lesson_order or STARTER_ORDER)
    return LessonStart(at=at, level=str(row.level or ""), lesson_order=order)


async def first_lesson_left(session, settings_obj, profile) -> LessonStart | None:
    """The start of a lesson this learner left, or None.

    ``profile`` answers first and costs nothing, so a learner with XP never adds a
    statement. How old the start may be is the caller's own rule.
    """
    if profile is None or not nothing_finished(profile) or not return_open(settings_obj, profile.user_id):
        return None
    return await last_lesson_start(session, profile.user_id)
