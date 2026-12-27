"""A first lesson that was left, and the goal for the year: the server's rules
(openspec/changes/early-days-retention, stage A).

Pure rules first, then the real records, reminder text, home moment, level change and
reports on SQLite and, when a disposable loopback database is configured, PostgreSQL.
The routes of the three clients are in ``test_early_days_platforms.py``.
"""
import importlib.util
import json
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError
from sqlalchemy import event, func, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.api.android_course import AndroidCourseTrackSwitchRequest, AndroidStudyPreferencesRequest
from app.api.course_tracks import CourseTrackSwitchRequest
from app.api.miniapp_preferences import CoursePreferencesUpdate, MomentAck, apply_course_preferences
from app.config import Settings, settings
from app.db.models.course_miniapp_event import (
    CLIENT_COURSE_MINIAPP_EVENT_NAMES, COURSE_MINIAPP_EVENT_NAMES, CourseMiniAppEvent,
)
from app.db.models.course_miniapp_profile import CourseMiniAppProfile
from app.db.models.course_progress import CourseProgress
from app.db.models.course_xp_event import CourseXpEvent
from app.db.models.smart_reminder_analysis import SmartReminderAnalysisSituationMonthly
from app.db.models.user import User
from app.services import course_lesson_start_grant as starts
from app.services import course_moments as moments
from app.services import course_year_review as home
from app.services.course_gamification_service import CourseGamificationService
from app.services.course_miniapp_profile_service import COURSE_DAILY_MINUTES, CourseMiniAppProfileService
from app.services.course_track_service import CourseTrackError, CourseTrackService
from app.services.hsk30_feature_service import Hsk30FeatureService
from app.services.smart_reminder_messages import MessageFacts, load_facts, situation
from tests.test_course_streak_freeze import PG_URL, FreezeFlowChecks

NOW = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
TODAY = NOW.date()
OPEN = SimpleNamespace(COURSE_FIRST_LESSON_RETURN_ENABLED=True, COURSE_FIRST_LESSON_RETURN_ALLOWLIST="",
                       COURSE_YEAR_GOAL_ENABLED=True, COURSE_YEAR_GOAL_ALLOWLIST="")
CLOSED = SimpleNamespace(COURSE_FIRST_LESSON_RETURN_ENABLED=False, COURSE_FIRST_LESSON_RETURN_ALLOWLIST="",
                         COURSE_YEAR_GOAL_ENABLED=False, COURSE_YEAR_GOAL_ALLOWLIST="")


def learner(**values):
    base = {"user_id": 1, "xp_total": 0, "last_activity_date": None, "moment_state": None,
            "timezone_offset_minutes": 0, "daily_minutes": 10, "streak_target_days": None}
    return SimpleNamespace(**{**base, **values})


def report(profile, day, key, action, *, starter=None):
    with patch.object(moments, "_local_today", return_value=day):
        return moments.acknowledge(profile, key, action, starter=starter)


class SwitchTests(unittest.TestCase):
    def test_both_switches_are_closed_by_default_and_open_for_the_listed(self):
        for name, is_open in (("COURSE_FIRST_LESSON_RETURN", starts.return_open), ("COURSE_YEAR_GOAL", home.year_goal_open)):
            self.assertIs(Settings.model_fields[name + "_ENABLED"].default, False)
            self.assertEqual(Settings.model_fields[name + "_ALLOWLIST"].default, "")
            for enabled, listed, expected in ((False, "", False), (False, "3", True), (False, " 7, 3 ", True),
                                              (False, "33", False), (True, "", True), (None, None, False), ("true", "", False)):
                conf = SimpleNamespace(**{name + "_ENABLED": enabled, name + "_ALLOWLIST": listed})
                self.assertIs(is_open(conf, 3), expected, (name, enabled, listed))
            self.assertFalse(is_open(SimpleNamespace(), 3))


class ReminderKindTests(unittest.TestCase):
    def test_a_left_first_lesson_stands_before_every_other_kind(self):
        ago = lambda n: TODAY - timedelta(days=n)
        others = {
            "daily": MessageFacts(TODAY), "streak": MessageFacts(TODAY, ago(1), 4), "review": MessageFacts(TODAY, None, 0, 9),
            "comeback": MessageFacts(TODAY, ago(3)), "long_break": MessageFacts(TODAY, ago(20)),
            "habit": MessageFacts(TODAY, ago(1), 1, 0, (ago(1), ago(12))),
            "slipping": MessageFacts(TODAY, ago(4), 0, 0, tuple(ago(n) for n in (8, 9, 10, 11))),
        }
        for kind, facts in others.items():
            self.assertEqual(situation(facts), kind)
            left = MessageFacts(**{**facts.__dict__, "left_first_lesson": True})
            self.assertEqual(situation(left), "unfinished")
            self.assertEqual(situation(left, allow_review=False), "unfinished")

    def test_no_text_tells_how_much_is_left_or_promises_the_kept_place(self):
        from app.services.smart_reminder_messages import POOLS, library_text
        for lang in ("uz", "ru", "tj"):
            for n in range(1, POOLS["unfinished"] + 1):
                body = library_text(f"unfinished.v{n}", lang, streak=0)
                self.assertNotRegex(body, r"[0-9%]|\{", (lang, n))
                self.assertLessEqual(len(body.split("\n", 1)[1]), 45, (lang, n))
        from app.services.notification_i18n import notification_message
        self.assertEqual(notification_message("smart.msg.unfinished.v7.title", "uz"), "")


class FirstLessonRuleTests(unittest.TestCase):
    def test_once_a_day_and_three_days_in_all(self):
        profile, seen = learner(), []
        for n in (0, 1, 5, 6, 40):
            day = TODAY + timedelta(days=n)
            seen.append(moments.first_lesson_due(profile, day))
            facts = report(profile, day, moments.first_lesson_key(day), "shown", starter=False)
            self.assertEqual([fact["payload"]["showing"] for fact in facts], [len(seen)] if seen[-1] else [])
            self.assertFalse(moments.first_lesson_due(profile, day))
            self.assertEqual(report(profile, day, moments.first_lesson_key(day), "shown"), [])
        self.assertEqual(seen, [True, True, True, False, False])
        self.assertEqual(json.loads(profile.moment_state)["first_lesson"]["n"], 3)

    def test_every_answer_is_recorded_with_its_kind_and_starter(self):
        for starter, action in ((True, "done"), (True, "harder"), (False, "easier"), (False, "close")):
            profile, key = learner(), moments.first_lesson_key(TODAY)
            shown = report(profile, TODAY, key, "shown", starter=starter)
            answered = report(profile, TODAY, key, action)
            self.assertEqual([fact["event"] for fact in shown + answered], ["moment_shown", "moment_completed"])
            self.assertEqual(answered[0]["payload"], {"kind": "first_lesson", "action": action, "starter": starter})
            # A lost `shown` report: the answer alone counts the showing.
            alone = report(learner(), TODAY, key, action, starter=starter)
            self.assertEqual([fact["event"] for fact in alone], ["moment_shown", "moment_completed"])

    def test_late_foreign_and_unknown_reports_change_nothing(self):
        profile = learner(moment_state='{"pending":{"kind":"ignite"},"first_lesson":{"day":"2026-12-20","n":1}}')
        before = profile.moment_state
        yesterday, tomorrow = (moments.first_lesson_key(TODAY + timedelta(days=n)) for n in (-1, 1))
        for key, action in ((yesterday, "shown"), (yesterday, "done"), (tomorrow, "shown"),
                            (moments.first_lesson_key(TODAY), "goal"), (moments.first_lesson_key(TODAY), "share")):
            self.assertEqual(report(profile, TODAY, key, action), [])
        self.assertEqual(profile.moment_state, before)
        report(profile, TODAY, moments.first_lesson_key(TODAY), "shown")
        # The single slot of the other moments is not touched.
        self.assertEqual(json.loads(profile.moment_state)["pending"], {"kind": "ignite"})

    def test_damaged_state_is_read_as_nothing(self):
        for state in ("{", "[]", '{"first_lesson":7}', '{"first_lesson":{"n":"x","day":3}}', '{"year_goal":[1]}',
                      '{"year_goal":{"year":2027,"day":"soon","shown":true}}'):
            profile = learner(moment_state=state)
            self.assertTrue(moments.first_lesson_due(profile, TODAY), state)
            self.assertTrue(moments.year_goal_due(profile, TODAY), state)


class YearGoalRuleTests(unittest.TestCase):
    def test_the_window_and_its_year(self):
        cases = {(2026, 12, 26): None, (2026, 12, 27): 2027, (2026, 12, 31): 2027, (2027, 1, 1): 2027,
                 (2027, 1, 31): 2027, (2027, 2, 1): None, (2027, 6, 15): None, (2027, 12, 27): 2028, (2028, 1, 2): 2028}
        for day, year in cases.items():
            self.assertEqual(moments.year_goal_year(date(*day)), year, day)
            self.assertIs(moments.year_goal_due(learner(), date(*day)), year is not None, day)

    def test_later_brings_it_once_more_after_three_days(self):
        profile, key = learner(), "year-goal:2027"
        self.assertEqual([fact["event"] for fact in report(profile, TODAY, key, "shown")], ["moment_shown"])
        self.assertEqual(report(profile, TODAY, key, "close")[0]["payload"],
                         {"kind": "year_goal", "action": "close", "year": 2027})
        due = [moments.year_goal_due(profile, TODAY + timedelta(days=n)) for n in range(5)]
        self.assertEqual(due, [False, False, False, True, True])
        again = TODAY + timedelta(days=3)
        facts = report(profile, again, key, "shown")
        self.assertEqual((facts[0]["payload"]["showing"], facts[0]["dedupe"]), (2, "2"))
        self.assertFalse(any(moments.year_goal_due(profile, again + timedelta(days=n)) for n in range(30)))
        # The next New Year asks again.
        self.assertTrue(moments.year_goal_due(profile, date(2027, 12, 27)))

    def test_a_promise_ends_the_question_for_that_year(self):
        profile, key = learner(daily_minutes=15), "year-goal:2027"
        report(profile, TODAY, key, "shown")
        facts = report(profile, TODAY, key, "goal")
        self.assertEqual(facts[0]["payload"], {"kind": "year_goal", "action": "goal", "year": 2027, "minutes": 15})
        self.assertEqual(json.loads(profile.moment_state)["year_goal"],
                         {"year": 2027, "minutes": 15, "day": TODAY.isoformat(), "shown": 1})
        self.assertFalse(moments.year_goal_due(profile, date(2027, 1, 20)))
        profile.daily_minutes = 30  # changed later in Settings: the promise stays what it was
        self.assertEqual(report(profile, TODAY, key, "goal"), [])
        self.assertEqual(report(profile, TODAY, key, "close"), [])
        self.assertEqual(report(profile, TODAY, key, "share")[0]["payload"]["minutes"], 15)

    def test_a_late_answer_is_not_another_showing(self):
        profile, key = learner(), "year-goal:2027"
        report(profile, TODAY, key, "shown")
        late = TODAY + timedelta(days=4)
        self.assertEqual([fact["event"] for fact in report(profile, late, key, "close")], ["moment_completed"])
        self.assertTrue(moments.year_goal_due(profile, late))
        # Asked on 31 January, answered after midnight: the word still counts.
        self.assertEqual([fact["event"] for fact in report(profile, date(2027, 2, 1), key, "goal")], ["moment_completed"])
        self.assertEqual(json.loads(profile.moment_state)["year_goal"]["minutes"], 10)

    def test_a_question_that_was_never_asked_has_no_answer(self):
        for day, key in ((date(2026, 12, 26), "year-goal:2027"), (date(2027, 2, 1), "year-goal:2027"),
                         (TODAY, "year-goal:2026"), (TODAY, "year-goal:2028")):
            for action in ("shown", "goal", "close", "share", "done", "easier"):
                profile = learner()
                self.assertEqual(report(profile, day, key, action), [], (day, key, action))
                self.assertIsNone(profile.moment_state)


class ContractTests(unittest.TestCase):
    def test_the_three_clients_share_the_two_keys_and_the_new_answers(self):
        for key, action in (("first-lesson:2026-12-28", "easier"), ("first-lesson:2026-12-28", "harder"),
                            ("year-goal:2027", "goal"), ("year-goal:2027", "share")):
            for model in (CoursePreferencesUpdate, AndroidStudyPreferencesRequest):
                self.assertEqual(model(moment={"key": key, "action": action}).moment.action, action)
        for key in ("first-lesson:2026", "first-lesson:2026-12-28:1", "year-goal:27", "year-goal:2027-01"):
            with self.assertRaises(ValidationError):
                MomentAck(key=key, action="shown")
        with self.assertRaises(ValidationError):
            MomentAck(key="year-goal:2027", action="easy")

    def test_the_condition_of_a_level_change_needs_a_level(self):
        for model in (CourseTrackSwitchRequest, AndroidCourseTrackSwitchRequest):
            self.assertFalse(model(target_track="hsk20").only_if_nothing_finished)
            self.assertTrue(model(target_track="hsk20", level="hsk1", only_if_nothing_finished=True).only_if_nothing_finished)
            with self.assertRaises(ValidationError):
                model(target_track="hsk20", only_if_nothing_finished=True)

    def test_the_record_of_a_left_start_is_nobodys_study_and_no_clients_event(self):
        self.assertNotIn(starts.LEFT_START_EVENT, COURSE_MINIAPP_EVENT_NAMES + CLIENT_COURSE_MINIAPP_EVENT_NAMES)
        named = [path for path in Path("app").rglob("*.py") if starts.LEFT_START_EVENT in path.read_text(encoding="utf-8")]
        self.assertEqual(named, [Path("app/services/course_lesson_start_grant.py")])


class EarlyDaysChecks(FreezeFlowChecks):
    """Account 1 is Free, account 2 is Pro (``FreezeFlowChecks``)."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        for name, value in vars(OPEN).items():
            started = patch.object(settings, name, value)
            started.start()
            self.addCleanup(started.stop)
        for user_id in (1, 2):
            await self.set_profile(user_id)

    async def level(self, value, user_id=1, completed=0):
        async with self.sessions() as session:
            (await session.get(User, user_id)).level = value
            progress = await session.scalar(select(CourseProgress).where(CourseProgress.user_id == user_id))
            if progress is None:
                progress = CourseProgress(user_id=user_id, current_step="intro", waiting_for="none", homework_status="none")
                session.add(progress)
            progress.level, progress.completed_lessons_count = value.replace("beginner", "hsk1"), completed
            await session.commit()

    async def start(self, *, ago=timedelta(minutes=30), level="hsk1", order=1, user_id=1, conf=OPEN):
        """One opening of a lesson (0 is Starter 0), ``ago`` before NOW."""
        async with self.sessions() as session:
            with patch.object(starts, "datetime", wraps=datetime) as clock:
                clock.now.return_value = NOW - ago
                kept = await starts.remember_left_start(session, conf, user_id=user_id, telegram_id=1000 + user_id,
                                                        level=level, lesson_order=order)
            await session.commit()
            return kept

    async def older(self, name, at, *, user_id=1, level="hsk1", order=1, key="old", payload=None):
        async with self.sessions() as session:
            session.add(CourseMiniAppEvent(user_id=user_id, telegram_id=1000 + user_id, event_name=name, source="qa",
                                           level=level, lesson_order=order, dedupe_key=key, payload_json=payload,
                                           created_at=at))
            await session.commit()

    async def home(self, *, day=TODAY, user_id=1, completed=0, conf=OPEN, current=None, now=NOW):
        async with self.sessions() as session:
            user = await session.get(User, user_id)
            profile = await session.scalar(select(CourseMiniAppProfile).where(CourseMiniAppProfile.user_id == user_id))
            with patch.object(home, "datetime", wraps=datetime) as clock:
                clock.now.return_value = now
                return (await home.home_state(session, user_id, profile, day, current, user=user, settings_obj=conf,
                                              completed=completed))["moment"]

    async def send(self, day=TODAY, user_id=1, **body):
        async with self.sessions() as session:
            with patch.object(moments, "_local_today", return_value=day):
                profile = await apply_course_preferences(CourseMiniAppProfileService(session), user_id,
                                                         CoursePreferencesUpdate(**body))
            await session.commit()
            return profile

    async def facts(self, name):
        async with self.sessions() as session:
            rows = (await session.scalars(select(CourseMiniAppEvent.payload_json).where(
                CourseMiniAppEvent.event_name == name).order_by(CourseMiniAppEvent.id))).all()
        return [json.loads(row) for row in rows]

    # ---- the record of the last start ------------------------------------------------

    async def test_one_row_for_each_account_is_renewed_at_every_opening(self):
        self.assertTrue(await self.start(ago=timedelta(hours=9), order=0))
        self.assertTrue(await self.start(ago=timedelta(hours=1), order=1))
        self.assertTrue(await self.start(ago=timedelta(hours=2), user_id=2, level="hsk3", order=4))
        async with self.sessions() as session:
            rows = (await session.scalars(select(CourseMiniAppEvent).order_by(CourseMiniAppEvent.user_id))).all()
            self.assertEqual([(row.user_id, row.level, row.lesson_order, row.session_id) for row in rows],
                             [(1, "hsk1", 1, None), (2, "hsk3", 4, None)])
            start = await starts.last_lesson_start(session, 1)
            self.assertEqual((start.at, start.level, start.lesson_order, start.starter),
                             (NOW - timedelta(hours=1), "hsk1", 1, False))
            # Another key and another name: never a permission to finish a lesson.
            self.assertFalse(await starts.has_recent_authorized_lesson_start(
                session, user_id=1, level="hsk1", lesson_order=1, now=NOW))

    async def test_nothing_is_written_while_closed_or_after_the_first_xp(self):
        self.assertFalse(await self.start(conf=CLOSED))
        await self.set_profile(xp_total=20, last_activity_date=TODAY)
        self.assertFalse(await self.start())
        async with self.sessions() as session:
            self.assertEqual(await session.scalar(select(func.count(CourseMiniAppEvent.id))), 0)

    async def test_an_opening_goes_on_when_its_record_cannot_be_kept(self):
        async with self.sessions() as session:
            (await session.get(User, 1)).full_name = "Kept"
            with patch.object(starts, "has_finished_nothing", side_effect=IntegrityError("x", {}, Exception("secret row"))), \
                    self.assertLogs("app.services.course_lesson_start_grant", "WARNING") as logs:
                self.assertFalse(await starts.remember_left_start(session, OPEN, user_id=1, telegram_id=1001,
                                                                  level="hsk1", lesson_order=1))
            await session.commit()
            self.assertEqual(await session.scalar(select(User.full_name).where(User.id == 1)), "Kept")
        self.assertNotIn("secret", logs.output[0])

    async def test_learners_who_left_before_the_switch_are_known_from_the_older_events(self):
        await self.older("android_lesson_started", NOW - timedelta(hours=30))
        await self.older("v3_lesson_authorized_start", NOW - timedelta(hours=3), order=1)
        await self.older("lesson_completed", NOW - timedelta(minutes=1))
        async with self.sessions() as session:
            self.assertEqual((await starts.last_lesson_start(session, 1)).at, NOW - timedelta(hours=3))
        await self.older("foundation_started", NOW - timedelta(hours=2), order=None)
        async with self.sessions() as session:
            start = await starts.last_lesson_start(session, 1)
            self.assertTrue(start.starter)
            self.assertIsNone(await starts.last_lesson_start(session, 2))

    # ---- R1: the reminder's kind -----------------------------------------------------

    async def left(self, now, user_id=1):
        async with self.sessions() as session:
            return (await load_facts(session, user_id, now=now)).left_first_lesson

    async def test_seven_local_days_and_not_the_eighth_in_three_time_zones(self):
        for offset in (0, 300, -480, 840):
            await self.set_profile(timezone_offset_minutes=offset)
            # Five minutes before midnight of the learner's own day.
            at = datetime(2026, 12, 21, 23, 55, tzinfo=timezone.utc) - timedelta(minutes=offset)
            await self.start(ago=NOW - at)
            local = lambda day, hour: datetime(2026, 12, day, hour, tzinfo=timezone.utc) - timedelta(minutes=offset)
            self.assertEqual([await self.left(local(*when)) for when in ((21, 23), (22, 1), (28, 23), (29, 0), (30, 12))],
                             [True, True, True, False, False], offset)
        # A changed zone moves the day with the learner.
        await self.set_profile(timezone_offset_minutes=0)
        at = datetime(2026, 12, 21, 20, 0, tzinfo=timezone.utc)
        await self.start(ago=NOW - at)
        self.assertFalse(await self.left(datetime(2026, 12, 29, 1, tzinfo=timezone.utc)))
        await self.set_profile(timezone_offset_minutes=300)  # the start is on the 22nd now
        self.assertTrue(await self.left(datetime(2026, 12, 29, 1, tzinfo=timezone.utc)))

    async def test_only_a_learner_who_left_and_never_finished_anything(self):
        self.assertFalse(await self.left(NOW))  # onboarding finished, no start
        await self.start()
        self.assertTrue(await self.left(NOW))
        self.assertFalse(await self.left(NOW, user_id=2))
        with patch.object(settings, "COURSE_FIRST_LESSON_RETURN_ENABLED", False):
            self.assertFalse(await self.left(NOW))
        await self.award(TODAY, "first")
        self.assertFalse(await self.left(NOW))

    # ---- R2: the question --------------------------------------------------------------

    async def test_thirty_minutes_after_the_last_start(self):
        await self.level("hsk1")
        await self.start(ago=timedelta(hours=8))
        await self.start(ago=timedelta(minutes=30) - timedelta(seconds=1))  # opened again: counted from here
        self.assertIsNone(await self.home())
        await self.start(ago=timedelta(minutes=30))
        self.assertEqual(await self.home(), {
            "kind": "first_lesson", "key": "first-lesson:2026-12-28", "starter": False, "lesson": 1,
            "choices": [{"action": "done"}, {"action": "easier", "starter": True},
                        {"action": "harder", "levels": ["hsk2", "hsk3", "hsk4"]}]})
        ignite = {"kind": "ignite", "key": "ignite:2026-12-28"}
        self.assertEqual(await self.home(current=ignite), ignite)
        self.assertIsNone(await self.home(conf=CLOSED))

    async def rows(self, level, *, order=1, completed=0, start_level=None):
        await self.level(level, completed=completed)
        await self.start(level=start_level or level.replace("beginner", "hsk1"), order=order)
        found = await self.home(completed=completed)
        return (found["starter"], found.get("lesson"),
                {row["action"]: row.get("level") or row.get("levels") or row.get("starter") for row in found["choices"]})

    async def test_every_row_works_for_this_learner(self):
        self.assertEqual(await self.rows("beginner", order=0),
                         (True, None, {"done": None, "harder": ["hsk1", "hsk2", "hsk3", "hsk4"]}))
        # Starter 0 opened from HSK 1 by choice: it goes on there, nothing is easier.
        self.assertEqual(await self.rows("hsk1", order=0), (True, None, {"done": None, "harder": ["hsk2", "hsk3", "hsk4"]}))
        self.assertEqual(await self.rows("hsk3"), (False, 1, {"done": None, "easier": "hsk2", "harder": ["hsk4"]}))
        self.assertEqual(await self.rows("hsk4"), (False, 1, {"done": None, "easier": "hsk3"}))
        # The learner has changed the level since: the course's own current lesson.
        self.assertEqual(await self.rows("hsk2", order=3, start_level="hsk1"),
                         (False, 1, {"done": None, "easier": "hsk1", "harder": ["hsk3", "hsk4"]}))
        # Lessons passed by a skip test would be lost with the level: only «go on».
        self.assertEqual(await self.rows("hsk2", order=5, completed=6), (False, 5, {"done": None}))
        self.assertEqual(await self.rows("hsk2", order=9, completed=6), (False, 7, {"done": None}))

    async def test_a_finished_starter_zero_is_not_offered_again(self):
        await self.older("foundation_completed", NOW - timedelta(days=3), payload='{"foundation_version":1}')
        self.assertEqual(await self.rows("hsk1"), (False, 1, {"done": None, "harder": ["hsk2", "hsk3", "hsk4"]}))

    async def test_the_new_hsk_offers_only_its_live_and_open_levels(self):
        async with self.sessions() as session:
            await Hsk30FeatureService(session).set_enabled(True)
            await session.commit()
        live = patch.object(Hsk30FeatureService, "live_levels", return_value=("nhsk1", "nhsk2"))
        with live:
            locked = await self.rows("nhsk1")
            await self.level("nhsk1", user_id=2)
            await self.start(user_id=2, level="nhsk1")
            pro = await self.home(user_id=2)
        async with self.sessions() as session:
            allowed = (await CourseTrackService(session).hsk30_access(await session.get(User, 1))).allowed
        self.assertFalse(allowed)
        self.assertEqual(locked, (False, 1, {"done": None}))
        self.assertEqual(pro["choices"], [{"action": "done"}, {"action": "harder", "levels": ["nhsk2"]}])
        with live:
            await self.level("nhsk2", user_id=2)
            await self.start(user_id=2, level="nhsk2")
            self.assertEqual((await self.home(user_id=2))["choices"], [{"action": "done"}, {"action": "easier", "level": "nhsk1"}])

    async def test_a_day_a_phone_and_three_showings_on_the_account(self):
        await self.level("hsk1")
        for n, expected in enumerate((True, True, True, False)):
            day, now = TODAY + timedelta(days=n), NOW + timedelta(days=n)
            await self.start(ago=timedelta(minutes=40) - timedelta(days=n))
            found = await self.home(day=day, now=now)
            self.assertIs(found is not None, expected, n)
            if found:
                await self.send(day, moment={"key": found["key"], "action": "shown"})
                self.assertIsNone(await self.home(day=day, now=now))  # any other phone, the same day
                await self.send(day, moment={"key": found["key"], "action": "done"})
                await self.send(day, moment={"key": found["key"], "action": "done"})
        self.assertEqual([fact["showing"] for fact in await self.facts("moment_shown")], [1, 2, 3])
        self.assertEqual(await self.facts("moment_completed"), [{"kind": "first_lesson", "action": "done", "starter": False}] * 3)

    async def test_the_first_xp_ends_it_for_ever(self):
        await self.level("hsk1")
        await self.start()
        key = (await self.home())["key"]
        await self.award(TODAY, "practice")
        later = TODAY + timedelta(days=30)
        self.assertIsNone(await self.home())
        self.assertIsNone(await self.home(day=date(2027, 2, 27), now=NOW + timedelta(days=61)))
        await self.send(moment={"key": key, "action": "shown"})  # the other phone still showed it
        await self.send(later, moment={"key": moments.first_lesson_key(later), "action": "easier"})
        self.assertEqual(await self.facts("moment_shown") + await self.facts("moment_completed"), [])
        self.assertNotIn("first_lesson", json.loads((await self.profile()).moment_state or "{}"))

    async def change(self, level, user_id=1, **options):
        async with self.sessions() as session:
            try:
                await CourseTrackService(session).change_level(await session.get(User, user_id), level, **options)
                await session.commit()
            except CourseTrackError as error:
                await session.rollback()
                return error.code, error.status_code
            return (await session.get(User, user_id)).level

    async def test_a_level_changes_only_while_nothing_was_finished(self):
        only = {"only_if_nothing_finished": True}
        await self.level("hsk3")
        self.assertEqual(await self.change("hsk2", **only), "hsk2")
        await self.level("hsk2", completed=9)  # a skip test, still without XP
        self.assertEqual(await self.change("hsk1", **only), ("course_already_started", 409))
        await self.level("hsk2")
        await self.award(TODAY, "first")
        await self.level("hsk2", completed=1)
        self.assertEqual(await self.change("hsk1", **only), ("course_already_started", 409))
        self.assertEqual(await self.change("hsk2", **only), ("course_already_started", 409))
        async with self.sessions() as session:
            progress = await session.scalar(select(CourseProgress).where(CourseProgress.user_id == 1))
            self.assertEqual((progress.level, progress.completed_lessons_count), ("hsk2", 1))
        # Another track asks for the switch of tracks, never for a silent reset.
        await self.level("hsk2", user_id=2)
        self.assertEqual(await self.change("nhsk1", user_id=2, **only), ("course_track_switch_required", 409))
        # Without the condition the learner's own choice works as before.
        self.assertEqual(await self.change("hsk1"), "hsk1")

    # ---- R3: the goal for the year -------------------------------------------------------

    async def studied(self, day, user_id=1, kind="lesson", ref=None):
        async with self.sessions() as session:
            session.add(CourseXpEvent(user_id=user_id, activity_type=kind, activity_ref=ref or f"{kind}:{day}", xp=10,
                                      activity_date=day, week_start=day - timedelta(days=day.weekday())))
            await session.commit()
        await self.set_profile(user_id, xp_total=10, last_activity_date=day)

    async def test_the_goal_of_the_year_is_for_a_learner_with_a_lesson_and_not_on_the_first_day(self):
        self.assertIsNone(await self.home())
        await self.studied(TODAY - timedelta(days=9), kind="voice")
        self.assertIsNone(await self.home())  # practice only
        await self.studied(TODAY)
        self.assertEqual(await self.home(), {"kind": "year_goal", "key": "year-goal:2027", "year": 2027, "current": 10,
                                             "choices": sorted(COURSE_DAILY_MINUTES)})
        self.assertIsNone(await self.home(conf=CLOSED))
        await self.studied(TODAY, user_id=2)
        self.assertIsNone(await self.home(user_id=2))  # the first study day
        self.assertEqual((await self.home(user_id=2, day=TODAY + timedelta(days=1)))["key"], "year-goal:2027")
        self.assertEqual([bool(await self.home(day=date(*day))) for day in
                          ((2026, 12, 26), (2026, 12, 27), (2027, 1, 31), (2027, 2, 1))], [False, True, True, False])

    async def test_the_learners_own_day_decides_the_edges(self):
        await self.studied(date(2026, 12, 20))
        for offset, now, expected in ((0, (2026, 12, 26, 23, 59), None), (300, (2026, 12, 26, 19, 0), 2027),
                                      (300, (2026, 12, 26, 18, 59), None), (-480, (2026, 12, 27, 7, 59), None),
                                      (-480, (2026, 12, 27, 8, 0), 2027), (300, (2027, 1, 31, 18, 59), 2027),
                                      (300, (2027, 1, 31, 19, 0), None), (-480, (2027, 2, 1, 7, 59), 2027)):
            day = CourseGamificationService._local_day(offset, datetime(*now, tzinfo=timezone.utc))
            found = await self.home(day=day)
            self.assertEqual(found and found["year"], expected, (offset, now))

    async def test_the_year_in_review_opens_first(self):
        for n in (3, 6, 8):
            await self.studied(TODAY - timedelta(days=n))
        self.assertEqual((await self.home())["kind"], "year")
        self.assertEqual((await self.home(current={"kind": "comeback"}))["kind"], "comeback")
        await self.send(moment={"key": "year:2026", "action": "shown"})
        self.assertEqual((await self.home())["kind"], "year_goal")

    async def test_one_request_saves_the_minutes_and_the_promise(self):
        await self.studied(TODAY - timedelta(days=2))
        await self.set_profile(daily_goal_xp=77, daily_plan_key="old", daily_plan_json="{}")
        await self.send(moment={"key": "year-goal:2027", "action": "shown"})
        self.assertIsNone(await self.home())
        self.assertEqual((await self.home(day=TODAY + timedelta(days=3)))["kind"], "year_goal")
        await self.send(daily_minutes=20, moment={"key": "year-goal:2027", "action": "goal"})
        await self.send(daily_minutes=20, moment={"key": "year-goal:2027", "action": "goal"})
        kept = await self.profile()
        self.assertEqual((kept.daily_minutes, kept.daily_goal_xp, kept.daily_plan_key), (20, 77, None))
        self.assertEqual(json.loads(kept.moment_state)["year_goal"]["minutes"], 20)
        self.assertIsNone(await self.home(day=date(2027, 1, 31)))
        self.assertEqual(await self.facts("moment_completed"),
                         [{"kind": "year_goal", "action": "goal", "year": 2027, "minutes": 20}])

    # ---- closed, and what it costs -----------------------------------------------------

    async def statements(self, conf, **options):
        seen = []

        def count(_connection, _cursor, statement, *_):
            if not statement.startswith(("SAVEPOINT", "RELEASE")):
                seen.append(statement)

        event.listen(self.engine.sync_engine, "before_cursor_execute", count)
        try:
            await self.home(conf=conf, **options)
        finally:
            event.remove(self.engine.sync_engine, "before_cursor_execute", count)
        return len(seen)

    async def test_the_ordinary_learner_pays_no_statement(self):
        await self.start()
        summer = {"day": date(2026, 7, 15)}
        without = await self.statements(None, **summer)
        self.assertEqual(await self.statements(CLOSED, **summer), without)
        self.assertGreater(await self.statements(OPEN, **summer), without)  # nothing finished yet
        await self.studied(date(2026, 7, 1))
        self.assertEqual(await self.statements(OPEN, **summer), without)
        self.assertEqual(await self.statements(CLOSED), await self.statements(None))
        async with self.sessions() as session:
            counted = []
            listen = lambda *args: counted.append(args[2])
            event.listen(self.engine.sync_engine, "before_cursor_execute", listen)
            await load_facts(session, 1, now=NOW)
            opened = len(counted)
            with patch.object(settings, "COURSE_FIRST_LESSON_RETURN_ENABLED", False):
                await load_facts(session, 1, now=NOW)
            event.remove(self.engine.sync_engine, "before_cursor_execute", listen)
        self.assertEqual(len(counted), 2 * opened)


class SQLiteEarlyDaysTests(EarlyDaysChecks, unittest.IsolatedAsyncioTestCase):
    postgres = False


@unittest.skipUnless(PG_URL, "Set disposable loopback SMART_REMINDER_TEST_DATABASE_URL")
class PostgreSQLEarlyDaysTests(EarlyDaysChecks, unittest.IsolatedAsyncioTestCase):
    postgres = True

    async def test_two_first_openings_at_one_moment_keep_one_row(self):
        import asyncio

        async def opened(order):
            async with self.sessions() as session:
                kept = await starts.remember_left_start(session, OPEN, user_id=1, telegram_id=1001, level="hsk1",
                                                        lesson_order=order)
                await session.commit()
                return kept

        # One clock for all four: patches that overlap in time would not put the real one back.
        with patch.object(starts, "datetime", wraps=datetime) as clock:
            clock.now.return_value = NOW
            kept = await asyncio.gather(*map(opened, (0, 0, 1, 1)))
        self.assertTrue(any(kept))
        self.assertIs(starts.datetime, datetime)
        async with self.sessions() as session:
            self.assertEqual(await session.scalar(select(func.count(CourseMiniAppEvent.id))), 1)

    async def test_the_migration_only_changes_the_check_and_keeps_the_history(self):
        from alembic.migration import MigrationContext
        from alembic.operations import Operations

        path = Path("alembic/versions/0185_smart_unfinished_situation.py")
        spec = importlib.util.spec_from_file_location("smart_unfinished_0185", path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        table = SmartReminderAnalysisSituationMonthly.__table__
        self.assertEqual(migration.TABLE, table.name)

        def run(connection):
            def checks():
                return sorted(one["name"] for one in inspect(connection).get_check_constraints(table.name))

            def write(situation):
                with connection.begin_nested():
                    connection.execute(table.insert().values(month=date(2026, 12, 1), situation=situation,
                                                             stage="provider_accepted", channel="telegram", fact_count=1))

            from app.db.models.smart_reminder_analysis import SITUATIONS
            before = checks()
            self.assertEqual(set(migration.AFTER), set(SITUATIONS))
            with Operations.context(MigrationContext.configure(connection)):
                write("daily")
                write("unfinished")
                with self.assertRaisesRegex(RuntimeError, "Refusing the downgrade"):
                    migration.downgrade()
                connection.execute(table.delete().where(table.c.situation == "unfinished"))
                migration.downgrade()
                with self.assertRaises(IntegrityError):
                    write("unfinished")
                migration.upgrade()
                write("unfinished")
            self.assertEqual(checks(), before)
            self.assertEqual(connection.execute(text(f"SELECT count(*) FROM {table.name}")).scalar(), 2)

        async with self.engine.connect() as connection:
            await connection.run_sync(run)
            await connection.rollback()


if __name__ == "__main__":
    unittest.main()
