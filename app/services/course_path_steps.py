"""The steps between the lessons: an exercise, a video of Lenta, an AI call.

``path_steps`` in the course map says what stands behind which lesson part and
whether it is done; the clients only draw it. Nothing is stored: a step is done
when the learner did its work, on the path or anywhere else, between the moment
the part before it was finished and the moment the next step of its family was
reached. Plan: ``openspec/changes/course-path-steps``.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import NamedTuple

from sqlalchemy import and_, case, func, select
from sqlalchemy.exc import SQLAlchemyError

from app.db.models.course_miniapp_event import CourseMiniAppEvent
from app.db.models.course_word_mastery import CourseWordMastery
from app.db.models.course_xp_event import CourseXpEvent
from app.db.models.story_series import StoryPartProgress
from app.services import course_training_hub, story_content
from app.services.course_v3_word_index import normalize_level
from app.services.entitlements import actions as A
from app.services.entitlements.engine import EntitlementEngine
from app.services.monitoring.backend import report_server_failure

logger = logging.getLogger(__name__)

STORY, VOICE = "story", "voice"
EXERCISE = "exercise"  # the family of the three tools below
TOOLS = ("recognition", "pronunciation", "mistakes")
WORK = {EXERCISE: ("training", "mistake_review"), VOICE: ("voice",)}  # course_xp_events.activity_type
# Recognition and pronunciation give no XP, so a finished one keeps this row instead. It is written by the
# server only and is no study, streak or XP anywhere: it tells the path and the day's plan that the work was done.
DRILL_EVENT = "practice_drill_finished"
DRILLS = ("recognition", "pronunciation")
DRILL_WORDS = 3  # so many words must have got a result in the last hour: the client's word alone is not enough
VOICE_EVERY = 3
DONE, OPEN, NEXT = "done", "open", "next"


class Step(NamedTuple):
    after: int  # the number of the lesson part it stands behind
    kind: str

    @property
    def family(self) -> str:
        return EXERCISE if self.kind in TOOLS else self.kind


def is_open(settings_obj, user) -> bool:
    """Opened for everybody, or this learner is on the list; never without Lenta and Trenirovka."""
    listed = str(user.id) in str(getattr(settings_obj, "COURSE_PATH_STEPS_ALLOWLIST", "") or "").replace(" ", "").split(",")
    return ((getattr(settings_obj, "COURSE_PATH_STEPS_ENABLED", False) is True or listed)
            and course_training_hub.is_open(settings_obj, user))


def layout(units: list[dict], *, stories: bool) -> list[Step]:
    """What stands where in a level, in the order of the path."""
    steps = []
    for number, unit in enumerate(units, 1):
        lessons = unit.get("lessons") or []
        parts = [one["n"] for one in lessons if not one.get("checkpoint")] or [one["n"] for one in lessons]
        if not parts:
            continue
        steps.append(Step(parts[min(1, len(parts) - 1)], TOOLS[(number - 1) % len(TOOLS)]))
        if stories:
            steps.append(Step(parts[-1], STORY))
        if number % VOICE_EVERY == 0:
            steps.append(Step(lessons[-1]["n"], VOICE))
    return steps


def windows(reached: list[Step], finished: dict[int, datetime]) -> list[tuple[datetime | None, datetime | None]]:
    """The time of every reached step of one family. A part passed by a skip test has no time of its own:
    its step counts from the last known one, and an open end means until now."""
    known, starts = None, []
    for step in reached:
        known = finished.get(step.after) or known
        starts.append(known)
    ends = [next((finished[later.after] for later in reached[i + 1:] if later.after in finished), None)
            for i in range(len(reached))]
    return list(zip(starts, ends, strict=True))


def story_turn(local_day: str, plan_size: int) -> bool:
    """Whether today's plan gives a place to a video: every third day in a plan of two, every second in a longer one."""
    return plan_size > 1 and date.fromisoformat(local_day).toordinal() % (3 if plan_size == 2 else 2) == 0


def _utc(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _day(moment: datetime, offset_minutes: int) -> str:
    return (_utc(moment) + timedelta(minutes=offset_minutes)).date().isoformat()


async def story_finished_on(session, user_id: int, local_day: str, offset_minutes: int) -> bool:
    """Whether a video was watched to its end on this local day."""
    start = datetime.combine(date.fromisoformat(local_day), datetime.min.time(), timezone.utc) - timedelta(minutes=offset_minutes)
    return await session.scalar(select(StoryPartProgress.part).where(
        StoryPartProgress.user_id == user_id, StoryPartProgress.finished_at >= start,
        StoryPartProgress.finished_at < start + timedelta(days=1)).limit(1)) is not None


async def drill_finished_on(session, user_id: int, local_day: str, offset_minutes: int) -> bool:
    """Whether an exercise was worked to its end on this local day."""
    start = datetime.combine(date.fromisoformat(local_day), datetime.min.time(), timezone.utc) - timedelta(minutes=offset_minutes)
    return await session.scalar(select(CourseMiniAppEvent.id).where(
        CourseMiniAppEvent.user_id == user_id, CourseMiniAppEvent.event_name == DRILL_EVENT,
        CourseMiniAppEvent.created_at >= start, CourseMiniAppEvent.created_at < start + timedelta(days=1)).limit(1)) is not None


async def remember_drill(session, user, feature: str, *, now: datetime | None = None) -> bool:
    """Keep that this exercise was finished. Call it after its results; it never costs the learner the report."""
    if feature not in DRILLS:
        return False
    now = now or datetime.now(timezone.utc)
    key = f"{feature}:{now:%Y%m%dT%H%M}"  # a report that is sent twice is one exercise
    mine = (CourseMiniAppEvent.user_id == user.id, CourseMiniAppEvent.event_name == DRILL_EVENT)
    try:
        async with session.begin_nested():
            worked = await session.scalar(select(func.count(CourseWordMastery.id)).where(
                CourseWordMastery.user_id == user.id, CourseWordMastery.skill == feature,
                CourseWordMastery.last_result_at >= now - timedelta(hours=1)))
            if int(worked or 0) < DRILL_WORDS or await session.scalar(
                    select(CourseMiniAppEvent.id).where(*mine, CourseMiniAppEvent.dedupe_key == key).limit(1)):
                return False
            session.add(CourseMiniAppEvent(user_id=user.id, telegram_id=user.telegram_id, event_name=DRILL_EVENT,
                                           source="course_server", dedupe_key=key, created_at=now))
        return True
    except SQLAlchemyError as exc:  # The class only: the message carries the row's own values.
        logger.warning("A finished exercise was not kept; error_type=%s", type(exc).__name__)
        return False


class PathSteps:
    """One learner's steps for one map. Make it only when ``is_open`` and the client knows the steps."""

    def __init__(self, session, settings_obj, user, *, level: str):
        self.session, self.user, self.level = session, user, normalize_level(level)
        media = getattr(settings_obj, "COURSE_STORIES_MEDIA_URL", "")
        self.films = {(one.id, part.n) for one in story_content.published(course_training_hub.is_listed(settings_obj, user))
                      if story_content.fits(one, self.level) for part in one.shown} if media else set()
        self._watched: dict[tuple[str, int], datetime] | None = None

    async def watched(self) -> dict[tuple[str, int], datetime]:
        """Every video this learner has watched to its end, and when."""
        if self._watched is None:
            self._watched = {(series, part): _utc(at) for series, part, at in await self.session.execute(
                select(StoryPartProgress.series, StoryPartProgress.part, StoryPartProgress.finished_at).where(
                    StoryPartProgress.user_id == self.user.id, StoryPartProgress.finished_at.is_not(None)))}
        return self._watched

    async def left(self) -> int:
        """The videos of the level that are not watched yet."""
        return len(self.films - (await self.watched()).keys()) if self.films else 0

    # ---------- the daily plan ----------

    async def story_done(self, local_day: str, offset_minutes: int) -> bool:
        return any(_day(at, offset_minutes) == local_day for at in (await self.watched()).values())

    async def story_allowed(self, access_policy) -> bool:
        """A video of the level is left and today's limit of new ones is not used up."""
        if not await self.left():
            return False
        return bool(access_policy is not None and access_policy.free_active
                    or (await EntitlementEngine(self.session).check(self.user, A.STORY_PART)).allowed)

    # ---------- the course path ----------

    async def _finished(self, steps: list[Step]) -> dict[int, datetime]:
        refs = {f"v3-part:{self.level}:{step.after}:complete": step.after for step in steps}
        rows = await self.session.execute(select(CourseXpEvent.activity_ref, CourseXpEvent.created_at).where(
            CourseXpEvent.user_id == self.user.id, CourseXpEvent.activity_ref.in_(refs)))
        return {refs[ref]: _utc(at) for ref, at in rows}

    async def _worked(self, spans: list[tuple[str, datetime | None, datetime | None]]) -> list[bool]:
        """For every span whether its family was worked on in it; one row of each table, however long the history is."""
        def inside(at, start, end, *limits):
            limits = [*limits, *([at >= start] if start is not None else []), *([at < end] if end is not None else [])]
            return func.max(case((and_(*limits), 1), else_=0))

        if not spans:
            return []
        row = (await self.session.execute(select(*(
            inside(CourseXpEvent.created_at, start, end, CourseXpEvent.activity_type.in_(WORK[family])).label(f"s{i}")
            for i, (family, start, end) in enumerate(spans))).where(
            CourseXpEvent.user_id == self.user.id,
            CourseXpEvent.activity_type.in_([kind for kinds in WORK.values() for kind in kinds])))).one()
        worked = [bool(value) for value in row]
        asked = [i for i, (family, *_) in enumerate(spans) if family == EXERCISE and not worked[i]]
        if asked:
            row = (await self.session.execute(select(*(
                inside(CourseMiniAppEvent.created_at, *spans[i][1:], CourseMiniAppEvent.id.is_not(None)).label(f"s{i}")
                for i in asked)).where(
                CourseMiniAppEvent.user_id == self.user.id, CourseMiniAppEvent.event_name == DRILL_EVENT))).one()
            for i, value in zip(asked, row, strict=True):
                worked[i] = bool(value)
        return worked

    async def view(self, units: list[dict], *, completed: int, mistakes: int) -> list[dict]:
        steps = layout(units, stories=bool(self.films))
        reached = [step for step in steps if step.after <= completed]
        finished = await self._finished(reached) if reached else {}
        state: dict[Step, str] = {}
        spans: dict[Step, tuple] = {}
        for family in (EXERCISE, VOICE, STORY):
            mine = [step for step in reached if step.family == family]
            for step, (start, end) in zip(mine, windows(mine, finished), strict=True):
                spans[step] = (family, start, end)
            if mine:
                state[mine[-1]] = OPEN  # an earlier one that was passed by is left out
        asked = [step for step in spans if step.family != STORY]
        for step, worked in zip(asked, await self._worked([spans[step] for step in asked]), strict=True):
            if worked:
                state[step] = DONE
        if self.films:
            times = (await self.watched()).values()
            for step, (family, start, end) in spans.items():
                if family == STORY and any((start is None or at >= start) and (end is None or at < end) for at in times):
                    state[step] = DONE

        ahead = await self.left()
        view = []
        for step in steps:
            now = state.get(step) if step in spans else NEXT
            if step.kind == STORY and now in (OPEN, NEXT):
                ahead -= 1
                if ahead < 0:
                    continue  # no video is left for it
            if now is not None:
                kind = TOOLS[0] if step.kind == "mistakes" and now == OPEN and not mistakes else step.kind
                view.append({"after": step.after, "kind": kind, "state": now})
        return view

    async def payload(self, units: list[dict], *, completed: int, mistakes: int, site: str) -> list[dict] | None:
        """The field ``path_steps``. It is extra: a failure leaves the path without steps and never costs the map."""
        try:
            async with self.session.begin_nested():
                return await self.view(units, completed=completed, mistakes=mistakes)
        except Exception:  # no learner data or exception text in telemetry
            logger.exception("Course path steps failed")
            report_server_failure("practice", "server_exception", site)
            return None
