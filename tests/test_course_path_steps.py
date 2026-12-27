"""The steps between the lessons and the video of the daily plan (openspec/changes/course-path-steps).

Pure rules first, then the real reads on SQLite and, when a disposable loopback database is configured,
on PostgreSQL (ANALYTICS_TEST_DATABASE_URL).
"""
import json
import re
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from sqlalchemy import event, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import app.main as main
from app.api.android_features import create_android_features_router
from app.api.miniapp_practice import create_miniapp_practice_router
from app.config import Settings
from app.db.base import Base
from app.db.models.course_miniapp_event import COURSE_MINIAPP_EVENT_NAMES, CourseMiniAppEvent
from app.db.models.course_miniapp_profile import CourseMiniAppProfile
from app.db.models.course_word_mastery import CourseWordMastery
from app.db.models.course_xp_event import CourseXpEvent
from app.db.models.story_series import StoryPartProgress
from app.services import course_path_steps as steps
from app.services.android_course_service import AndroidCourseService
from app.services.course_lesson_plan_service import COURSE_V3_DATA_ROOT
from app.services.course_path_steps import EXERCISE, STORY, VOICE, PathSteps, Step
from app.services.course_quests_service import CourseQuestsService
from app.services.course_today_service import CourseTodayService
from app.services.daily_plan_service import DailyPlanService, plan_key
from tests import test_analytics_platform_chain as platforms
from tests import test_android_course_api as android
from tests.test_android_course_api import _isolate_analytics_sessions, _settings, _user
from tests.test_daily_plan_service import signals

PG_URL = platforms.URL
NOW = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc)
MEDIA = "https://media.example.test"


def switches(**values):
    return SimpleNamespace(**{"COURSE_STORIES_ENABLED": True, "COURSE_STORIES_ALLOWLIST": "", "COURSE_STORIES_MEDIA_URL": MEDIA,
                              "COURSE_PATH_STEPS_ENABLED": True, "COURSE_PATH_STEPS_ALLOWLIST": "", **values})


def learner(uid=1, status="free"):
    return SimpleNamespace(id=uid, telegram_id=1000 + uid, status=status)


def units(*sizes):
    """Lessons of these sizes; the last part of each is the review, as in the real maps."""
    rows, number = [], 0
    for size in sizes:
        lessons = []
        for place in range(1, size + 1):
            number += 1
            lessons.append({"n": number, "checkpoint": place == size})
        rows.append({"lessons": lessons})
    return rows


class RuleTests(unittest.TestCase):
    def test_closed_until_the_owner_opens_it_and_never_without_lenta(self):
        fields = Settings.model_fields
        self.assertIs(fields["COURSE_PATH_STEPS_ENABLED"].default, False)
        self.assertEqual(fields["COURSE_PATH_STEPS_ALLOWLIST"].default, "")
        for expected, values in (
            (False, {"COURSE_PATH_STEPS_ENABLED": False}),
            (True, {}),
            (True, {"COURSE_PATH_STEPS_ENABLED": False, "COURSE_PATH_STEPS_ALLOWLIST": "7, 1"}),
            (False, {"COURSE_PATH_STEPS_ENABLED": False, "COURSE_PATH_STEPS_ALLOWLIST": "11"}),
            (False, {"COURSE_STORIES_ENABLED": False}),
            (False, {"COURSE_STORIES_ENABLED": False, "COURSE_PATH_STEPS_ALLOWLIST": "1"}),
        ):
            with self.subTest(values):
                self.assertIs(steps.is_open(switches(**values), learner()), expected)
        self.assertFalse(steps.is_open(switches(), learner(status="blocked")))
        self.assertFalse(steps.is_open(SimpleNamespace(), learner()))

    def test_where_the_steps_stand(self):
        self.assertEqual(steps.layout(units(5, 4, 3), stories=True), [
            Step(2, "recognition"), Step(4, STORY),
            Step(7, "pronunciation"), Step(8, STORY),
            Step(11, "mistakes"), Step(11, STORY), Step(12, VOICE)])
        self.assertEqual([one.kind for one in steps.layout(units(5, 4, 3), stories=False)],
                         ["recognition", "pronunciation", "mistakes", "voice"])
        self.assertEqual(steps.layout([{"lessons": []}, *units(1)], stories=True),
                         [Step(1, "pronunciation"), Step(1, STORY)])

    def test_every_real_course_gets_them_and_no_step_stands_behind_nothing(self):
        for level in ("hsk1", "hsk2", "hsk3", "hsk4", "nhsk1", "nhsk2", "nhsk3"):
            with self.subTest(level):
                course = json.loads((COURSE_V3_DATA_ROOT / f"{level}.json").read_text(encoding="utf-8"))["units"]
                numbers = {one["n"] for unit in course for one in unit["lessons"]}
                found = steps.layout(course, stories=True)
                self.assertTrue({one.after for one in found} <= numbers)
                self.assertEqual(sum(one.kind == STORY for one in found), len(course))
                self.assertEqual(sum(one.family == EXERCISE for one in found), len(course))
                self.assertEqual(sum(one.kind == VOICE for one in found), len(course) // 3)
                self.assertEqual([one.after for one in found], sorted(one.after for one in found))
                self.assertTrue({"test", "dictionary"}.isdisjoint(one.kind for one in found))

    def test_the_clients_know_the_same_steps(self):
        root = COURSE_V3_DATA_ROOT.parents[2]
        page = (root / "app/static/course-v3.html").read_text(encoding="utf-8")
        kotlin = (root / "android/app/src/main/java/com/pomp/hskai/domain/model/Course.kt").read_text(encoding="utf-8")
        kinds = {*steps.TOOLS, STORY, VOICE}
        self.assertEqual({*re.findall(r"(\w+):\"open", re.search(r"PATH_SCREENS=\{([^}]*)}", page)[1]), STORY}, kinds)
        for name, expected in (("PathStepKind", kinds), ("PathStepState", {steps.DONE, steps.OPEN, steps.NEXT})):
            self.assertEqual(set(re.search(rf"enum class {name} \{{ ([^}}]*) }}", kotlin)[1].lower().split(", ")), expected)

    def test_a_steps_time_ends_where_the_next_one_begins(self):
        a, b, c = Step(2, "recognition"), Step(7, "pronunciation"), Step(11, "mistakes")
        day = {n: NOW + timedelta(days=n) for n in (2, 7, 11)}
        self.assertEqual(steps.windows([a, b, c], day),
                         [(day[2], day[7]), (day[7], day[11]), (day[11], None)])
        # The skip test leaves no time for the parts it passed.
        self.assertEqual(steps.windows([a, b, c], {2: day[2]}), [(day[2], None), (day[2], None), (day[2], None)])
        self.assertEqual(steps.windows([a, b, c], {11: day[11]}),
                         [(None, day[11]), (None, day[11]), (day[11], None)])

    def test_a_video_never_makes_the_plan_longer(self):
        for minutes, size in ((5, 1), (10, 2), (20, 3), (30, 4)):
            with self.subTest(minutes):
                day = signals(daily_minutes=minutes, plan_size=size)
                before = DailyPlanService.build(day)
                after = DailyPlanService.build(day, story=True)
                self.assertEqual(len(after), len(before))
                self.assertEqual(after[0], before[0], "the lesson stays first")
                self.assertEqual(sum(task["t"] == "story" for task in after), int(size > 1))
        self.assertEqual(DailyPlanService.build(signals()), DailyPlanService.build(signals(), story=False))

    def test_which_days_have_a_video(self):
        month = [(date(2026, 12, 1) + timedelta(days=n)).isoformat() for n in range(30)]
        self.assertEqual([sum(steps.story_turn(day, size) for day in month) for size in (1, 2, 3, 4)], [0, 10, 15, 15])

    def test_an_app_that_does_not_know_the_task_never_sees_it(self):
        tasks = [{"t": "continue_lesson", "ref": "part:13"}, {"t": "story"}]
        old = DailyPlanService.hydrate(tasks, signals())
        self.assertEqual([task["type"] for task in old["tasks"]], ["continue_lesson"])
        self.assertEqual(old["total"], 1)
        new = DailyPlanService.hydrate(tasks, signals(done_types_today=frozenset({"story"})), stories=True)
        self.assertEqual([(task["type"], task["done"]) for task in new["tasks"]], [("continue_lesson", False), ("story", True)])


class LearnerChecks:
    postgres = False
    level = "hsk2"  # it has films
    course = units(5, 4, 4, 5)  # exercises after 2, 7, 11, 15; videos after 4, 8, 12, 17; the call after 13

    async def asyncSetUp(self):
        self.schema = ""
        if self.postgres:
            url = make_url(PG_URL)
            if url.host not in {"127.0.0.1", "localhost", "::1"}:
                self.fail("PostgreSQL path tests require a loopback database")
            self.schema = "path_steps_" + uuid4().hex
            self.admin = create_async_engine(url)
            async with self.admin.begin() as connection:
                await connection.execute(text(f'CREATE SCHEMA "{self.schema}"'))
            self.engine = create_async_engine(url, connect_args={"server_settings": {"search_path": self.schema}})
        else:
            self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        _isolate_analytics_sessions(self, self.sessions)
        self.user = _user(1, 1001, "Ali", level=self.level)
        async with self.sessions() as db, db.begin():
            db.add_all([self.user, _user(2, 1002, "Vali", level=self.level)])
        self.asked = []
        event.listen(self.engine.sync_engine, "before_cursor_execute",
                     lambda c, cur, sql, *rest: self.asked.append(sql) if sql.startswith("SELECT") else None)

    async def asyncTearDown(self):
        await self.engine.dispose()
        if self.schema:
            async with self.admin.begin() as connection:
                await connection.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))
            await self.admin.dispose()

    async def add(self, *rows):
        async with self.sessions() as db, db.begin():
            db.add_all(rows)

    @staticmethod
    def did(kind, at, ref=None, uid=1):
        day = at.date()
        return CourseXpEvent(user_id=uid, activity_type=kind, activity_ref=ref or f"{kind}:{at.isoformat()}", xp=5,
                             activity_date=day, week_start=day - timedelta(days=day.weekday()), created_at=at)

    def lesson(self, order, at, level=None, uid=1):
        return self.did("lesson", at, f"v3-part:{level or self.level}:{order}:complete", uid)

    @staticmethod
    def film(series, part, at, uid=1):
        return StoryPartProgress(user_id=uid, series=series, part=part, platform="telegram", day=NOW.date(),
                                 check_word="好", started_at=(at or NOW) - timedelta(minutes=5), finished_at=at)

    async def path(self, completed, *, mistakes=1, level=None, course=None, **values):
        async with self.sessions() as db:
            found = await PathSteps(db, switches(**values), self.user, level=level or self.level).payload(
                course or self.course, completed=completed, mistakes=mistakes, site="v3_course_map")
        return {(one["after"], one["kind"]): one["state"] for one in found}

    async def test_a_new_learner_sees_what_is_ahead_and_nothing_to_do(self):
        path = await self.path(0)
        self.assertEqual(set(path.values()), {"next"})
        self.assertEqual(list(path), [(2, "recognition"), (4, "story"), (7, "pronunciation"), (8, "story"),
                                      (11, "mistakes"), (12, "story"), (13, "voice"), (15, "recognition"), (17, "story")])

    async def test_a_step_opens_ticks_itself_and_stays_done(self):
        await self.add(self.did("training", NOW - timedelta(hours=1)), self.lesson(2, NOW))
        self.assertEqual((await self.path(2))[2, "recognition"], "open", "an exercise before the step is not the step's")
        await self.add(self.did("training", NOW + timedelta(minutes=3)))
        self.assertEqual((await self.path(2))[2, "recognition"], "done")
        await self.add(self.lesson(7, NOW + timedelta(days=3)))
        path = await self.path(7)
        self.assertEqual((path[2, "recognition"], path[7, "pronunciation"]), ("done", "open"))

    async def test_any_of_the_three_exercises_does_it_and_a_call_or_a_lesson_does_not(self):
        await self.add(self.lesson(2, NOW), self.did("voice", NOW + timedelta(minutes=1)), self.lesson(3, NOW + timedelta(minutes=2)))
        self.assertEqual((await self.path(3))[2, "recognition"], "open")
        await self.add(self.did("mistake_review", NOW + timedelta(minutes=3)))
        self.assertEqual((await self.path(3))[2, "recognition"], "done")

    async def worked(self, words, at, *, feature="recognition", uid=1):
        """Results of so many words, as the exercises and the pronunciation service keep them."""
        async with self.sessions() as db, db.begin():
            for zh in "好你他她们我是不"[:words]:
                row = await db.scalar(select(CourseWordMastery).where(
                    CourseWordMastery.user_id == uid, CourseWordMastery.skill == feature, CourseWordMastery.zh == zh))
                if row is None:
                    db.add(CourseWordMastery(user_id=uid, skill=feature, zh=zh, due_on=at.date(), last_result_at=at))
                else:
                    row.last_result_at = at

    async def finish(self, at, *, feature="recognition", words=8):
        await self.worked(words, at, feature=feature)
        async with self.sessions() as db:
            kept = await steps.remember_drill(db, self.user, feature, now=at)
            await db.commit()
            return kept

    async def test_a_finished_exercise_without_xp_does_the_step_and_it_stays_done(self):
        """Recognition and pronunciation give no XP: until 2026-12-27 nothing told that they were done."""
        self.assertTrue(await self.finish(NOW - timedelta(minutes=5)))
        await self.add(self.lesson(2, NOW))
        self.assertEqual((await self.path(2))[2, "recognition"], "open", "an exercise before the step is not the step's")
        self.assertTrue(await self.finish(NOW + timedelta(minutes=3), feature="pronunciation"))
        self.assertEqual((await self.path(2))[2, "recognition"], "done")
        # The same words again behind the next step: the first one keeps its tick.
        await self.add(self.lesson(7, NOW + timedelta(days=3)))
        self.assertEqual((await self.path(7))[7, "pronunciation"], "open")
        self.assertTrue(await self.finish(NOW + timedelta(days=4), feature="pronunciation"))
        path = await self.path(7)
        self.assertEqual((path[2, "recognition"], path[7, "pronunciation"]), ("done", "done"))
        async with self.sessions() as db:
            xp = await db.scalar(select(func.count(CourseXpEvent.id)).where(CourseXpEvent.activity_type != "lesson"))
            self.assertEqual(xp, 0, "no XP and no study day")
            self.assertNotIn(steps.DRILL_EVENT, COURSE_MINIAPP_EVENT_NAMES, "no client can write it")

    async def test_the_clients_word_alone_is_not_enough_and_one_report_is_one_exercise(self):
        self.assertFalse(await self.finish(NOW, words=0))
        self.assertFalse(await self.finish(NOW, words=steps.DRILL_WORDS - 1))
        await self.worked(8, NOW - timedelta(hours=2))
        async with self.sessions() as db:
            self.assertFalse(await steps.remember_drill(db, self.user, "recognition", now=NOW), "the results are old")
            self.assertFalse(await steps.remember_drill(db, self.user, "memorize", now=NOW))
        self.assertEqual([await self.finish(NOW), await self.finish(NOW), await self.finish(NOW, feature="pronunciation")],
                         [True, False, True])
        async with self.sessions() as db:
            with patch.object(db, "scalar", side_effect=SQLAlchemyError("secret row")), self.assertLogs(steps.logger, "WARNING") as logs:
                self.assertFalse(await steps.remember_drill(db, self.user, "recognition", now=NOW + timedelta(minutes=9)))
            self.assertNotIn("secret", logs.output[0])
            self.assertEqual(await db.scalar(text("SELECT 1")), 1)

    async def test_what_was_passed_by_is_not_a_debt(self):
        await self.add(*(self.lesson(n, NOW + timedelta(days=n)) for n in (2, 4, 7, 8, 11, 12, 13)))
        path = await self.path(13)
        self.assertEqual({key: value for key, value in path.items() if value != "next"},
                         {(11, "mistakes"): "open", (12, "story"): "open", (13, "voice"): "open"})
        await self.add(self.did("training", NOW + timedelta(days=8)), self.did("voice", NOW + timedelta(days=14)))
        path = await self.path(13)
        self.assertEqual((path[7, "pronunciation"], path[11, "mistakes"], path[13, "voice"]), ("done", "open", "done"))
        self.assertNotIn((2, "recognition"), path)

    async def test_without_a_mistake_the_turn_goes_to_the_characters(self):
        await self.add(self.lesson(11, NOW))
        self.assertIn((11, "recognition"), await self.path(11, mistakes=0))
        await self.add(self.did("mistake_review", NOW + timedelta(minutes=1)))
        self.assertEqual((await self.path(11, mistakes=0))[11, "mistakes"], "done", "a repaired mistake is not renamed")

    async def test_a_video_of_the_tab_counts_and_an_unfinished_one_does_not(self):
        series = next(one.id for one in steps.story_content.published() if self.level in one.levels)
        await self.add(self.lesson(4, NOW), self.film(series, 1, None))
        self.assertEqual((await self.path(4))[4, "story"], "open")
        await self.add(self.film(series, 2, NOW + timedelta(days=1)))
        self.assertEqual((await self.path(4))[4, "story"], "done")

    async def test_no_more_video_steps_than_videos_left(self):
        parts = [(one.id, part.n) for one in steps.story_content.published() if self.level in one.levels for part in one.shown]
        await self.add(self.lesson(4, NOW), *(self.film(*one, NOW - timedelta(days=9)) for one in parts[:-2]))
        path = await self.path(4)
        self.assertEqual({key: value for key, value in path.items() if key[1] == "story"},
                         {(4, "story"): "open", (8, "story"): "next"})
        await self.add(*(self.film(*one, NOW + timedelta(hours=1)) for one in parts[-2:]))
        path = await self.path(4)
        self.assertEqual({key: value for key, value in path.items() if key[1] == "story"}, {(4, "story"): "done"})

    async def test_every_level_has_video_steps_as_lenta_has_series_for_it(self):
        for level in ("hsk1", "hsk2", "hsk3", "hsk4", "nhsk1", "nhsk2", "nhsk3"):
            self.assertEqual((await self.path(0, level=level))[4, "story"], "next", level)

    async def test_a_level_without_films_and_a_server_without_the_videos(self):
        with patch.object(steps.story_content, "published", return_value=[]):
            no_films = await self.path(5)
        for path in (no_films, await self.path(5, COURSE_STORIES_MEDIA_URL="")):
            self.assertNotIn("story", {kind for _, kind in path})
            self.assertIn((2, "recognition"), path)

    async def test_another_learner_and_another_level_change_nothing(self):
        await self.add(self.lesson(2, NOW), self.did("training", NOW + timedelta(minutes=1), uid=2),
                       self.lesson(7, NOW - timedelta(days=9), level="nhsk2"), self.lesson(7, NOW, uid=2))
        path = await self.path(2)
        self.assertEqual((path[2, "recognition"], path[7, "pronunciation"]), ("open", "next"))

    async def test_a_skip_test_has_no_time_and_leaves_one_open_step(self):
        await self.add(self.did("training", NOW))
        path = await self.path(18)
        self.assertEqual({value for (_, kind), value in path.items() if kind in steps.TOOLS}, {"done"})
        self.assertEqual([key for key, value in path.items() if value == "open"], [(13, "voice"), (17, "story")])

    async def test_at_most_three_reads_however_long_the_course_is(self):
        course = units(*[6] * 40)
        await self.add(*(self.lesson(n, NOW + timedelta(hours=n)) for n in range(1, 241)),
                       *(self.did("training", NOW + timedelta(hours=n, minutes=5)) for n in range(1, 241)))
        self.asked.clear()
        path = await self.path(240, course=course)
        self.assertEqual(sum(value == "done" for value in path.values()), 40)
        self.assertLessEqual(len(self.asked), 3)

    async def test_a_failure_costs_the_steps_and_never_the_map(self):
        async with self.sessions() as db:
            path = PathSteps(db, switches(), self.user, level=self.level)
            with patch.object(path, "view", side_effect=RuntimeError("boom")), \
                    patch.object(steps, "report_server_failure") as report, self.assertLogs(steps.logger, "ERROR"):
                self.assertIsNone(await path.payload(self.course, completed=1, mistakes=0, site="v3_course_map"))
            self.assertEqual(await db.scalar(text("SELECT 1")), 1)
        report.assert_called_once_with("practice", "server_exception", "v3_course_map")

    # ---------- the video of the daily plan ----------

    async def today(self, day, *, profile, known=True, policy=None):
        async with self.sessions() as db:
            service = CourseTodayService(db)
            with patch("app.services.course_today_service.VoicePracticeService", return_value=SimpleNamespace(
                    remaining_free_sessions=AsyncMock(return_value=0))), \
                    patch("app.services.learning_signals.local_day_key", return_value=day):
                return await service.payload(
                    self.user, profile=profile, progress=SimpleNamespace(completed_lessons_count=3, level=self.level),
                    level=self.level, is_paid=False,
                    access_policy=policy or SimpleNamespace(free_active=False, requirement_for=lambda **_: "open"),
                    path=PathSteps(db, switches(), self.user, level=self.level) if known else None)

    @staticmethod
    def profile(offset=0):
        return CourseMiniAppProfile(user_id=1, goal="hsk_exam", daily_minutes=20, start_mode="lesson_1",
                                    timezone_offset_minutes=offset, current_streak=2)

    @staticmethod
    def day(turn=True):
        return next(day for n in range(3) if steps.story_turn(day := (NOW.date() + timedelta(days=n)).isoformat(), 3) is turn)

    async def test_the_plan_gets_a_video_and_ticks_it_on_the_learners_own_day(self):
        profile, day = self.profile(offset=300), self.day()
        plan = await self.today(day, profile=profile)
        self.assertEqual([task["type"] for task in plan["tasks"]].count("story"), 1)
        self.assertEqual(plan["total"], 3)
        series = next(one.id for one in steps.story_content.published() if self.level in one.levels)
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=300)

        async def done():
            return next(task for task in (await self.today(day, profile=profile))["tasks"] if task["type"] == "story")["done"]

        await self.add(self.film(series, 1, midnight - timedelta(minutes=1)), self.film(series, 2, midnight + timedelta(days=1)))
        self.assertFalse(await done())
        await self.add(self.film(series, 3, midnight + timedelta(minutes=1)))
        self.assertTrue(await done())
        async with self.sessions() as db:
            self.assertTrue(await steps.story_finished_on(db, 1, day, 300))
            self.assertFalse(await steps.story_finished_on(db, 2, day, 300))
            self.assertFalse(await steps.story_finished_on(db, 1, (date.fromisoformat(day) + timedelta(days=5)).isoformat(), 300))

    async def test_the_exercise_of_the_plan_is_done_on_the_learners_own_day(self):
        profile, day = self.profile(offset=300), self.day(turn=False)
        profile.daily_plan_key = plan_key(level=self.level, local_day=day)
        profile.daily_plan_json = json.dumps([{"t": "skill_drill", "skill": "characters"}, {"t": "voice_dialog"}])
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=300)

        async def done(known=True):
            return [task["done"] for task in (await self.today(day, profile=profile, known=known))["tasks"]]

        for at in (midnight - timedelta(minutes=1), midnight + timedelta(days=1)):
            await self.finish(at)
        self.assertEqual(await done(), [False, False])
        await self.finish(midnight + timedelta(minutes=1))
        self.assertEqual(await done(), [True, False])
        self.assertEqual(await done(known=False), [True, False], "every client, the installed ones too")
        async with self.sessions() as db:
            self.assertFalse(await steps.drill_finished_on(db, 2, day, 300))

    async def test_a_day_without_a_video_and_an_old_app_get_the_plan_of_before(self):
        off, day = self.day(turn=False), self.day()
        self.assertEqual(await self.today(off, profile=self.profile()), await self.today(off, profile=self.profile(), known=False))
        before = await self.today(day, profile=self.profile(), known=False)
        self.assertNotIn("story", [task["type"] for task in before["tasks"]])
        self.assertEqual(before["total"], 2, "this learner has nothing for the third place")
        # The same learner on two devices: the old app leaves the video of the kept plan out.
        profile = self.profile()
        self.assertEqual((await self.today(day, profile=profile))["total"], 3, "the video takes the empty place")
        kept = profile.daily_plan_json
        self.assertEqual((await self.today(day, profile=profile, known=False))["total"], 2)
        self.assertEqual(profile.daily_plan_json, kept)

    async def test_nothing_to_give(self):
        day = self.day()
        parts = [(one.id, part.n) for one in steps.story_content.published() if self.level in one.levels for part in one.shown]
        await self.add(*(self.film(*one, NOW - timedelta(days=9)) for one in parts))
        self.assertNotIn("story", [task["type"] for task in (await self.today(day, profile=self.profile()))["tasks"]])

    async def test_the_limit_of_the_day_is_the_one_of_lenta(self):
        with patch.object(steps, "EntitlementEngine") as engine:
            engine.return_value.check = AsyncMock(return_value=SimpleNamespace(allowed=False))
            plan = await self.today(self.day(), profile=self.profile())
            self.assertNotIn("story", [task["type"] for task in plan["tasks"]])
            self.assertEqual(engine.return_value.check.call_args.args[1], steps.A.STORY_PART)
            free = await self.today(self.day(), profile=self.profile(), policy=SimpleNamespace(
                free_active=True, requirement_for=lambda **_: "open"))
            self.assertIn("story", [task["type"] for task in free["tasks"]])

    async def test_yesterdays_chest_counts_the_video_of_that_day(self):
        profile, day = self.profile(), self.day()
        tasks = [{"t": "voice_dialog"}, {"t": "story"}, {"t": "skill_drill", "skill": "characters"}]
        profile.daily_plan_key, profile.daily_plan_json = plan_key(level=self.level, local_day=day), json.dumps(tasks)
        noon = datetime.fromisoformat(day + "T12:00:00+00:00")
        await self.add(self.did("voice", noon))
        earned = []

        async def kept():
            earned.clear()
            async with self.sessions() as db:
                service = CourseQuestsService(db, SimpleNamespace(COURSE_QUESTS_ENABLED=True, COURSE_QUESTS_ALLOWLIST=""))
                with patch.object(service, "_earn", side_effect=lambda user, profile, day, chests: earned.extend(chests)):
                    await service.keep_last_plan(self.user, profile=profile, progress=SimpleNamespace(completed_lessons_count=3),
                                                 now=noon + timedelta(days=1))
            return list(earned)

        before = await kept()
        series = next(one.id for one in steps.story_content.published() if self.level in one.levels)
        await self.add(self.film(series, 1, noon))
        self.assertNotIn("all", before)
        self.assertNotIn("all", await kept(), "the exercise of that day is not done yet")
        await self.finish(noon)
        self.assertIn("all", await kept())


class ExercisePagesTests(unittest.TestCase):
    def test_both_web_exercises_tell_their_end_and_leaving_them_does_not(self):
        for page, report in (("recognition", "reportWrong"), ("pronunciation", "reportResults")):
            source = Path(f"app/static/course_v3_{page}.html").read_text(encoding="utf-8")
            finish = source.split("function finish(){", 1)[1].split("\nfunction ", 1)[0]
            self.assertIn(f"{report}(true)", finish, page)
            self.assertNotIn(f"{report}()", finish, page)
            # `pagehide` hands its event over: only a real `true` is an end.
            self.assertIn(f'addEventListener("pagehide",{report})', source, page)
            self.assertIn("var done=arguments[0]===true;", source, page)
            self.assertIn("if(done)body.finished=true", source, page)


class SQLiteLearnerTests(LearnerChecks, unittest.IsolatedAsyncioTestCase):
    pass


@unittest.skipUnless(PG_URL, "Set disposable loopback ANALYTICS_TEST_DATABASE_URL")
class PostgreSQLLearnerTests(LearnerChecks, unittest.IsolatedAsyncioTestCase):
    postgres = True


class AndroidMapTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        _isolate_analytics_sessions(self, self.sessions)
        async with self.sessions() as db, db.begin():
            db.add(_user(1, 1001, "Ali", level="hsk2"))

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def map(self, opened, **asked):
        settings = _settings()
        for name, value in vars(switches(COURSE_PATH_STEPS_ENABLED=opened)).items():
            setattr(settings, name, value)
        async with self.sessions() as db:
            token = await android.AndroidCourseServiceTests._token(self, db)
            return await AndroidCourseService(db, settings).course_map(token, **asked)

    async def test_only_an_app_that_draws_the_steps_gets_them(self):
        self.assertNotIn("path_steps", await self.map(True))
        self.assertNotIn("path_steps", await self.map(False, path_steps=True))
        steps_of_the_map = (await self.map(True, path_steps=True))["path_steps"]
        self.assertEqual(steps_of_the_map[0], {"after": 2, "kind": "recognition", "state": "next"})
        self.assertIn("story", {one["kind"] for one in steps_of_the_map})


@unittest.skipUnless(PG_URL, "Set disposable loopback ANALYTICS_TEST_DATABASE_URL")
class EveryClientTests(unittest.IsolatedAsyncioTestCase):
    """The real routes of the Mini App, the learner PWA and Android, each with its own sign-in."""
    asyncSetUp = platforms.CoursePlatformChainTests.asyncSetUp
    asyncTearDown = platforms.CoursePlatformChainTests.asyncTearDown
    telegram_headers = platforms.CoursePlatformChainTests.telegram_headers
    pwa_headers = platforms.CoursePlatformChainTests.pwa_headers
    android_headers = platforms.CoursePlatformChainTests.android_headers

    def switch(self, **values):
        for name, value in vars(switches(**values)).items():
            setattr(self.settings, name, value)
            self.stack.enter_context(patch.object(main.settings, name, value, create=True))

    async def maps(self):
        android = await self.android_headers()
        answers = {
            "telegram": await self.client.get("/api/v3/map", headers=self.telegram_headers()),
            "pwa": await self.client.post("/api/v3/pwa/map", headers=await self.pwa_headers(), json={}),
            "android": await self.client.get("/api/v3/android/course/map?steps=1", headers=android),
            "old android": await self.client.get("/api/v3/android/course/map", headers=android)}
        for name, answer in answers.items():
            self.assertEqual(answer.status_code, 200, (name, answer.text))
        return {name: answer.json() for name, answer in answers.items()}

    async def test_the_same_steps_everywhere_but_for_an_old_app(self):
        self.learner.add_api_route("/api/v3/map", main.v3_course_map, methods=["GET"])
        self.learner.add_api_route("/api/v3/pwa/map", main.pwa_course_map, methods=["POST"])
        self.switch(COURSE_PATH_STEPS_ENABLED=False)
        for name, answer in (await self.maps()).items():
            self.assertNotIn("path_steps", answer, name)
        self.switch()
        opened = await self.maps()
        self.assertNotIn("path_steps", opened.pop("old android"))
        for name, answer in opened.items():
            self.assertEqual(answer["path_steps"][0], {"after": 2, "kind": "recognition", "state": "next"}, name)
            self.assertEqual(answer["path_steps"], opened["telegram"]["path_steps"], name)

    async def test_the_end_of_an_exercise_is_kept_on_every_client_and_leaving_it_is_not(self):
        self.learner.include_router(create_miniapp_practice_router(session_factory=self.sessions, settings_obj=self.settings))
        self.learner.include_router(create_android_features_router(session_factory=self.sessions, settings_obj=self.settings))
        ways = {"/api/v3/practice/report": self.telegram_headers(), "/api/v3/pwa/practice/report": await self.pwa_headers(),
                "/api/v3/android/practice/report": await self.android_headers()}
        body = {"feature": "recognition", "level": "hsk1", "language": "uz",
                "results": [{"hanzi": zh, "correct": True} for zh in ("好", "你", "学生")]}

        async def kept():
            async with self.sessions() as db:
                return (await db.scalars(select(CourseMiniAppEvent.user_id).where(
                    CourseMiniAppEvent.event_name == steps.DRILL_EVENT))).all()

        for number, (path, headers) in enumerate(ways.items(), 1):
            left = await self.client.post(path, headers=headers, json=body)
            self.assertEqual((left.status_code, len(await kept())), (200, number - 1), (path, left.text))
            ended = await self.client.post(path, headers=headers, json={**body, "finished": True})
            self.assertEqual((ended.status_code, len(await kept())), (200, number), (path, ended.text))
            # Everything said right: the pronunciation has only its end to tell.
            alone = await self.client.post(path, headers=headers, json={**body, "feature": "pronunciation", "results": [], "finished": True})
            self.assertEqual((alone.status_code, len(await kept())), (200, number), (path, alone.text))
        self.assertEqual(len(set(await kept())), 3)


if __name__ == "__main__":
    unittest.main()
