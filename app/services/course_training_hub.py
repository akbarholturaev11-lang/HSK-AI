"""Trenirovka: one tab for the voice call and every practice tool.

``training`` in the course map is both the switch of the new tabs (Lenta and
Trenirovka, openspec/changes/story-series-training-hub) and the numbers on the
cards. Without it every client keeps today's tabs.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select

from app.db.models.course_word_mastery import WORD_MASTERY_SKILLS, CourseWordMastery, in_practice
from app.db.models.story_series import StoryPartProgress
from app.repositories.bot_setting_repo import BotSettingRepository
from app.services import story_content
from app.services.course_v3_word_index import normalize_level
from app.services.course_mistake_service import CourseMistakeService
from app.services.course_mistake_target_store import CourseMistakeTargetStore
from app.services.monitoring.backend import report_server_failure
from app.services.user_access_state_service import UserAccessState, UserAccessStateService

logger = logging.getLogger(__name__)

FIRST_DAY = timedelta(days=1)  # it belongs to the first lesson
OPENED_AT = "course_stories_opened_at"


async def remember_opening(session, settings_obj, *, now: datetime | None = None) -> None:
    """Keeps the day Lenta and Trenirovka opened for everybody: Admin compares the time before it with the time after.
    Written once, by the first round of the scheduler with the open switch; a pause later does not move it."""
    store = BotSettingRepository(session)
    if getattr(settings_obj, "COURSE_STORIES_ENABLED", False) is True and await store.get(OPENED_AT) is None:
        await store.set(OPENED_AT, (now or datetime.now(timezone.utc)).isoformat())


def is_listed(settings_obj, user) -> bool:
    """The accounts that see Lenta before everybody, and its hidden parts too: they check them on a real phone."""
    return str(user.id) in str(getattr(settings_obj, "COURSE_STORIES_ALLOWLIST", "") or "").replace(" ", "").split(",")


def is_open(settings_obj, user) -> bool:
    """Opened for everybody, or this learner is on the list; never for a blocked account."""
    return ((getattr(settings_obj, "COURSE_STORIES_ENABLED", False) is True or is_listed(settings_obj, user))
            and UserAccessStateService.classify(user) != UserAccessState.BLOCKED)


def series(settings_obj, user) -> int:
    """How many series Lenta has at all. With none the clients say so without asking the feed."""
    return len(story_content.published(is_listed(settings_obj, user))) if getattr(settings_obj, "COURSE_STORIES_MEDIA_URL", "") else 0


async def news(session, settings_obj, user, *, now: datetime | None = None) -> str | None:
    """The picture of the window that shows Lenta as a new section, or None when this learner needs no window.

    No window on the account's first day, without a series for the learner's level, or after a part was watched.
    The accounts on the list see it all the same: they check it.
    """
    media = str(getattr(settings_obj, "COURSE_STORIES_MEDIA_URL", "") or "").rstrip("/")
    if not media or not is_open(settings_obj, user):
        return None
    listed, level = is_listed(settings_obj, user), normalize_level(getattr(user, "level", None))
    mine = [one for one in story_content.published(listed) if listed or story_content.fits(one, level)]
    if not mine:
        return None
    if not listed:
        created = user.created_at if user.created_at.tzinfo else user.created_at.replace(tzinfo=timezone.utc)
        if (now or datetime.now(timezone.utc)) - created < FIRST_DAY or await session.scalar(
                select(StoryPartProgress.part).where(StoryPartProgress.user_id == user.id).limit(1)) is not None:
            return None
    chosen = next((one for one in mine if story_content.fits(one, level)), mine[0])
    return f"{media}/{chosen.shown[0].poster}"


async def waiting(session, user, *, today: date) -> dict[str, int]:
    """What waits today: words the practice brings back, per skill, and open mistakes of the learner's track."""
    due = dict((await session.execute(
        select(CourseWordMastery.skill, func.count()).where(
            CourseWordMastery.user_id == user.id,
            CourseWordMastery.skill.in_(WORD_MASTERY_SKILLS),
            CourseWordMastery.due_on <= today,
            in_practice(),
        ).group_by(CourseWordMastery.skill))).all())
    track = CourseMistakeService._track_for_level(getattr(user, "level", None))
    mistakes = await CourseMistakeTargetStore(session).counts(user.id, track=track)
    return {**{skill: int(due.get(skill, 0)) for skill in WORD_MASTERY_SKILLS},
            "mistakes": sum(mistakes.values())}


async def payload(session, user, *, local_date: str, site: str) -> dict[str, int]:
    """The field ``training`` of the course map. The numbers are extra: a failure
    leaves the cards without them and never costs the map or the new tabs."""
    try:
        async with session.begin_nested():
            return await waiting(session, user, today=date.fromisoformat(local_date))
    except Exception:  # no learner data or exception text in telemetry
        logger.exception("Trenirovka numbers failed")
        report_server_failure("practice", "server_exception", site)
        return {}
