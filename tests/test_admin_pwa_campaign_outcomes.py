"""Synthetic authenticated cohort. No user identity or receipt leaves HSK AI."""
from dataclasses import replace
from datetime import timedelta
import json
import unittest

from app.admin_api.pwa_analytics_campaign import Acquisition, campaign_outcomes
from app.db.models.course_miniapp_event import CourseMiniAppEvent as Event
from app.db.models.user import User
from tests import test_course_learning_loop_business as business
from tests import test_course_learning_loop_postgres as pg


T = business.STAMP


class CampaignTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = business.BusinessTests.asyncSetUp
    asyncTearDown = business.BusinessTests.asyncTearDown
    payment = business.BusinessTests.payment

    def member(self, platform="android"):
        return Acquisition(1, 1, platform, T, "recall-01", "lesson-uz-a", "post", True, True)

    async def aggregate(self, db, entries, hours=193):
        return await campaign_outcomes(
            db, entries, start=T, end=T + timedelta(hours=1), as_of=T + timedelta(hours=hours),
            coverage_since=T, revision=1)

    async def test_no_handoff_or_mismatched_owner_never_creates_credit(self):
        member = self.member()
        async with self.sessions() as db:
            for group in ([], [replace(member, verified=False)], [replace(member, redeemed_by=2)],
                          [replace(member, new_learner=False)], [replace(member, source="test@example.com")],
                          [member, replace(member, source="other")], [member, self.member("telegram")]):
                self.assertIsNone(await self.aggregate(db, group))
            self.assertFalse(db.new or db.deleted or db.dirty)

    async def test_platforms_repeats_payments_and_immature_windows(self):
        async with self.sessions() as db:
            (await db.get(User, 1)).created_at = T
            for platform in ("android", "iphone_pwa", "telegram"):
                tag = json.dumps({"client": platform}, separators=(",", ":"))
                for name, minutes in [
                    ("android_lesson_started" if platform == "android" else "lesson_started", 1),
                    ("test_completed", 2), ("test_completed", 3), ("lesson_completed", 7 * 1440 + 2),
                ]:
                    db.add(Event(user_id=1, event_name=name, payload_json=tag, created_at=T + timedelta(minutes=minutes)))
            await self.payment(db, 1, T + timedelta(days=1), payment_status="pending", screenshot_file_id="synthetic")
            await self.payment(db, 1, T + timedelta(days=2), payment_status="rejected")
            await db.flush()
            for platform in ("android", "iphone_pwa", "telegram"):
                entry = self.member(platform)
                report = await self.aggregate(db, [entry, entry])
                self.assertEqual(report["counts"], {
                    "learners": 1, "firstLesson": 1, "testCompleted": 1, "firstPro": 0,
                    "renewals": 0, "d7Eligible": 1, "d7": 1,
                })
                self.assertNotIn("synthetic", json.dumps(report))
                self.assertNotIn("account", json.dumps(report))
            early = await self.aggregate(db, [self.member()], 160)
            self.assertFalse(early["complete"])
            self.assertEqual(early["counts"]["d7Eligible"], 0)
            self.assertIsNone(early["counts"]["firstPro"])
            await self.payment(db, 1, T + timedelta(days=4))
            await self.payment(db, 1, T + timedelta(days=5))
            paid = await self.aggregate(db, [self.member()])
            self.assertEqual(paid["counts"]["firstPro"], 1)
            self.assertFalse(db.new or db.deleted or db.dirty)


@unittest.skipUnless(pg.URL, "isolated PostgreSQL")
class CampaignPostgresTests(CampaignTests):
    asyncSetUp = business.BusinessPostgresTests.asyncSetUp
    asyncTearDown = business.BusinessPostgresTests.asyncTearDown
