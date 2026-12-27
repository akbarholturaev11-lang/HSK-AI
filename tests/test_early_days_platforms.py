"""The left first lesson and the goal for the year through the real routes of the Mini App,
the learner PWA and Android, each with its own sign-in, on PostgreSQL
(openspec/changes/early-days-retention, stage A).

Run with ANALYTICS_TEST_DATABASE_URL pointing at a disposable loopback database.
"""
import json
import re
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from sqlalchemy import event, select, update

import app.main as main
from app.api.course_tracks import create_course_tracks_router
from app.api.miniapp_preferences import create_miniapp_preferences_router
from app.db.models.course_miniapp_event import CourseMiniAppEvent as Event
from app.db.models.course_miniapp_profile import CourseMiniAppProfile
from app.db.models.course_progress import CourseProgress
from app.db.models.course_xp_event import CourseXpEvent
from app.db.models.user import User
from app.services import course_lesson_start_grant as starts
from app.services.course_gamification_service import CourseGamificationService
from tests import test_analytics_platform_chain as platforms

SWITCHES = {"COURSE_FIRST_LESSON_RETURN_ENABLED": True, "COURSE_FIRST_LESSON_RETURN_ALLOWLIST": "",
            "COURSE_YEAR_GOAL_ENABLED": True, "COURSE_YEAR_GOAL_ALLOWLIST": ""}
SUMMER, WINTER = datetime(2026, 7, 15).date(), datetime(2026, 12, 28).date()


@unittest.skipUnless(platforms.URL.startswith("postgresql+asyncpg://"), "set ANALYTICS_TEST_DATABASE_URL")
class EarlyDaysSurfacesTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = platforms.CoursePlatformChainTests.asyncTearDown
    telegram_headers = platforms.CoursePlatformChainTests.telegram_headers
    pwa_headers = platforms.CoursePlatformChainTests.pwa_headers
    android_headers = platforms.CoursePlatformChainTests.android_headers
    admin_read = platforms.CoursePlatformChainTests.admin_read

    async def asyncSetUp(self):
        await platforms.CoursePlatformChainTests.asyncSetUp(self)
        self.switch(**SWITCHES)
        self.learner.include_router(create_miniapp_preferences_router(session_factory=self.sessions,
                                                                      settings_obj=self.settings))
        self.learner.include_router(create_course_tracks_router(session_factory=self.sessions, settings_obj=self.settings))
        self.learner.add_api_route("/api/v3/map", main.v3_course_map, methods=["GET"])
        self.learner.add_api_route("/api/v3/pwa/map", main.pwa_course_map, methods=["POST"])
        self.headers = {1: self.telegram_headers(), 2: await self.pwa_headers(), 3: await self.android_headers()}
        self.day = SUMMER
        self.stack.enter_context(patch.object(
            CourseGamificationService, "_local_day", side_effect=lambda *_args, **_kwargs: self.day))

    def switch(self, **values):
        for name, value in values.items():
            setattr(self.settings, name, value)
            self.stack.enter_context(patch.object(main.settings, name, value, create=True))

    async def ask(self, uid, telegram, android, body=None):
        """The same request on each client: GET without a body, POST with one."""
        path = android if uid == 3 else telegram.replace("/api/v3/", "/api/v3/pwa/") if uid == 2 else telegram
        return await (self.client.get(path, headers=self.headers[uid]) if body is None
                      else self.client.post(path, headers=self.headers[uid], json=body))

    async def map(self, uid):
        answer = await (self.client.post("/api/v3/pwa/map", headers=self.headers[2], json={}) if uid == 2
                        else self.ask(uid, "/api/v3/map", "/api/v3/android/course/map"))
        self.assertEqual(answer.status_code, 200, answer.text)
        return answer.json()

    async def moment(self, uid):
        return (await self.map(uid))["progress"]["moment"]

    async def open_lesson(self, uid, order=1):
        path = f"/api/v3/android/course/lesson/{order}"
        return await self.ask(uid, "/api/v3/lesson/start", path,
                              None if uid == 3 else {"lesson_id": order, "level": "hsk1"})

    async def open_starter(self, uid):
        answer = await self.ask(uid, "/api/v3/lesson/foundation", "/api/v3/android/course/foundation")
        self.assertEqual(answer.status_code, 200, answer.text)
        self.assertTrue(answer.json()["foundation"]["cards"])

    async def report(self, uid, key, action, **body):
        answer = await self.ask(uid, "/api/v3/preferences", "/api/v3/android/preferences/study",
                                {**body, "moment": {"key": key, "action": action}})
        self.assertEqual(answer.status_code, 200, answer.text)

    async def change(self, uid, level, **condition):
        return await self.ask(uid, "/api/v3/course-tracks/switch", "/api/v3/android/course/tracks/switch",
                              {"target_track": "hsk20", "level": level, **condition})

    async def rest(self, **ago):
        """The learner stays away: every start is this much older."""
        async with self.sessions() as db, db.begin():
            await db.execute(update(Event).values(created_at=Event.created_at - timedelta(**ago)))

    async def value(self, statement):
        async with self.sessions() as db:
            return await db.scalar(statement)

    async def account(self, uid, **values):
        async with self.sessions() as db, db.begin():
            user = await db.get(User, uid)
            for name, value in values.items():
                setattr(user, name, value)

    async def studied(self, uid, day):
        async with self.sessions() as db, db.begin():
            profile = await db.scalar(select(CourseMiniAppProfile).where(CourseMiniAppProfile.user_id == uid))
            profile.xp_total, profile.last_activity_date = 10, day
            db.add(CourseXpEvent(user_id=uid, activity_type="lesson", activity_ref=f"lesson:{day}", xp=10,
                                 activity_date=day, week_start=day - timedelta(days=day.weekday())))

    async def records(self, name=starts.LEFT_START_EVENT):
        async with self.sessions() as db:
            return (await db.execute(select(Event.user_id, Event.level, Event.lesson_order).where(
                Event.event_name == name).order_by(Event.user_id))).all()

    async def test_every_client_keeps_the_start_and_asks_the_same_question(self):
        for uid in self.headers:
            with self.subTest(uid=uid):
                self.assertIsNone(await self.moment(uid))  # onboarding finished, no lesson opened
                self.assertEqual((await self.open_lesson(uid)).status_code, 200)
                self.assertIsNone(await self.moment(uid))
                await self.rest(minutes=29)
                self.assertIsNone(await self.moment(uid))
                # Opened again: the time is counted from the evening, on Android too.
                self.assertEqual((await self.open_lesson(uid)).status_code, 200)
                await self.rest(minutes=29)
                self.assertIsNone(await self.moment(uid))
                await self.rest(minutes=2)
                found = await self.moment(uid)
                self.assertEqual(found, {
                    "kind": "first_lesson", "key": "first-lesson:2026-07-15", "starter": False, "lesson": 1,
                    "choices": [{"action": "done"}, {"action": "easier", "starter": True},
                                {"action": "harder", "levels": ["hsk2", "hsk3", "hsk4"]}]})
                await self.report(uid, found["key"], "shown")
                self.assertIsNone(await self.moment(uid))
                await self.report(uid, found["key"], "done")
        self.assertEqual(await self.records(), [(1, "hsk1", 1), (2, "hsk1", 1), (3, "hsk1", 1)])
        async with self.sessions() as db:
            facts = (await db.execute(select(Event.user_id, Event.event_name, Event.payload_json).where(
                Event.source == "course_moments").order_by(Event.user_id, Event.id))).all()
        self.assertEqual([(uid, name) for uid, name, _ in facts],
                         [(uid, name) for uid in (1, 2, 3) for name in ("moment_shown", "moment_completed")])
        self.assertEqual({json.dumps(json.loads(payload), sort_keys=True) for _, name, payload in facts
                          if name == "moment_completed"},
                         {'{"action": "done", "kind": "first_lesson", "starter": false}'})

    async def test_starter_zero_is_known_on_every_client(self):
        for uid in self.headers:
            with self.subTest(uid=uid):
                await self.account(uid, level="beginner")
                await self.map(uid)
                await self.open_starter(uid)
                await self.rest(minutes=31)
                found = await self.moment(uid)
                self.assertEqual((found["starter"], [row["action"] for row in found["choices"]], found["choices"][1]["levels"]),
                                 (True, ["done", "harder"], ["hsk1", "hsk2", "hsk3", "hsk4"]))
        self.assertEqual(await self.records(), [(uid, "hsk1", 0) for uid in (1, 2, 3)])

    async def test_a_refused_opening_is_no_start(self):
        for uid in self.headers:
            self.assertEqual((await self.open_lesson(uid, 5)).status_code, 403, uid)
        self.assertEqual(await self.records(), [])
        refused = await self.client.get("/api/v3/lesson/foundation")
        self.assertEqual(refused.status_code, 401)

    async def test_the_record_never_lets_a_lesson_be_finished(self):
        await self.open_starter(1)
        async with self.sessions() as db, db.begin():
            row = await db.scalar(select(Event).where(Event.event_name == starts.LEFT_START_EVENT))
            row.lesson_order = 1
        done = await self.client.post("/api/v3/lesson/complete", headers=self.headers[1],
                                      json={"lesson_id": 1, "level": "hsk1"})
        self.assertEqual(done.status_code, 403, done.text)

    async def test_an_easier_level_and_a_stale_second_phone(self):
        condition = {"only_if_nothing_finished": True}
        for uid in self.headers:
            with self.subTest(uid=uid):
                await self.account(uid, level="hsk3")
                await self.map(uid)
                changed = await self.change(uid, "hsk2", **condition)
                self.assertEqual((changed.status_code, changed.json()["active_level"]), (200, "hsk2"))
                await self.studied(uid, SUMMER)
                async with self.sessions() as db, db.begin():
                    progress = await db.scalar(select(CourseProgress).where(CourseProgress.user_id == uid))
                    progress.level, progress.completed_lessons_count = "hsk2", 1
                refused = await self.change(uid, "hsk1", **condition)
                self.assertEqual((refused.status_code, refused.json()["error"]), (409, "course_already_started"))
                self.assertEqual(await self.value(select(User.level).where(User.id == uid)), "hsk2")
                self.assertEqual(await self.value(select(CourseProgress.completed_lessons_count).where(
                    CourseProgress.user_id == uid)), 1)
                self.assertEqual((await self.ask(uid, "/api/v3/course-tracks/switch", "/api/v3/android/course/tracks/switch",
                                                 {"target_track": "hsk20", **condition})).status_code, 422)
                # Without the field the learner's own choice works as before.
                self.assertEqual((await self.change(uid, "hsk1")).status_code, 200)
        native = await self.client.post("/api/v3/native/course-tracks/switch", headers=self.headers[3],
                                        json={"target_track": "hsk20", "level": "hsk1", **condition})
        self.assertEqual(native.status_code, 422)

    async def test_the_goal_for_the_year_is_one_request_on_every_client(self):
        self.day = WINTER
        for uid in self.headers:
            with self.subTest(uid=uid):
                await self.map(uid)
                await self.studied(uid, WINTER - timedelta(days=2))
                found = await self.moment(uid)
                self.assertEqual(found, {"kind": "year_goal", "key": "year-goal:2027", "year": 2027, "current": 10,
                                         "choices": [5, 10, 15, 20, 30]})
                await self.report(uid, found["key"], "shown")
                await self.report(uid, found["key"], "goal", daily_minutes=20)
                self.assertIsNone(await self.moment(uid))
                self.day = WINTER + timedelta(days=5)
                self.assertIsNone(await self.moment(uid))
                self.day = WINTER
                profile = await self.value(select(CourseMiniAppProfile).where(CourseMiniAppProfile.user_id == uid))
                self.assertEqual((profile.daily_minutes, json.loads(profile.moment_state)["year_goal"]["minutes"]), (20, 20))

    async def cost(self, call):
        """The statements of one request, without savepoints."""
        seen = []

        def count(_connection, _cursor, statement, *_):
            if not statement.startswith(("SAVEPOINT", "RELEASE", "ROLLBACK")):
                seen.append(statement)

        event.listen(self.engine.sync_engine, "before_cursor_execute", count)
        try:
            await call()
        finally:
            event.remove(self.engine.sync_engine, "before_cursor_execute", count)
        return len(seen)

    async def test_closed_is_the_app_of_today_and_xp_costs_nothing(self):
        for uid in self.headers:
            with self.subTest(uid=uid):
                self.switch(**{**SWITCHES, "COURSE_FIRST_LESSON_RETURN_ENABLED": False, "COURSE_YEAR_GOAL_ENABLED": False})
                await self.map(uid)
                await self.open_lesson(uid)
                await self.rest(minutes=45)
                closed = await self.map(uid)
                self.assertIsNone(closed["progress"]["moment"])
                costs = {"map": await self.cost(lambda: self.map(uid)), "lesson": await self.cost(lambda: self.open_lesson(uid)),
                         "starter": await self.cost(lambda: self.open_starter(uid))}
                self.assertEqual(await self.records(), [row for row in await self.records() if row[0] != uid])
                await self.studied(uid, SUMMER - timedelta(days=1))
                closed_with_xp = await self.cost(lambda: self.map(uid))
                self.switch(**SWITCHES)
                self.assertEqual(await self.cost(lambda: self.map(uid)), closed_with_xp)
                self.assertLessEqual(await self.cost(lambda: self.open_lesson(uid)), costs["lesson"] + 1)
                self.assertLessEqual(await self.cost(lambda: self.open_starter(uid)), costs["starter"] + 1)

    async def test_no_admin_report_counts_the_record(self):
        for uid in self.headers:
            await self.open_starter(uid)

        async def read(platform, section):
            metrics = json.dumps((await self.admin_read(platform, section))["metrics"], sort_keys=True)
            return re.sub(r"\d{4}-\d\d-\d\dT[0-9:.+]+", "<read at>", metrics)

        views = [(platform, section) for platform in ("overall", "android", "iphone_pwa") for section in ("course", "overview")]
        before = {view: await read(*view) for view in views}
        async with self.sessions() as db, db.begin():
            await db.execute(Event.__table__.delete().where(Event.event_name == starts.LEFT_START_EVENT))
        for view, metrics in before.items():
            self.assertEqual(await read(*view), metrics, view)


if __name__ == "__main__":
    unittest.main()
