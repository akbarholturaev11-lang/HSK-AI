"""The existing feedback asks about Lenta: who, when, where, and what is kept
(openspec/changes/story-series-training-hub, owner's order of 2026-12-26)."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.android_features import create_android_features_router
from app.bot.handlers import admin, feedback as chat
from app.bot.keyboards.feedback import TOPIC_DISLIKED, TOPIC_LIKED
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.bot_feedback import BotFeedback
from app.db.models.course_miniapp_event import CourseMiniAppEvent
from app.db.models.story_series import StoryPartProgress
from app.db.models.user import User
from app.services import bot_feedback_service
from app.services.admin_notify_service import AdminNotifyService
from app.services.desktop_auth_service import DesktopAuthService

ALI, BEK, SAM = 1, 2, 3
OPEN = SimpleNamespace(COURSE_STORIES_ENABLED=True, COURSE_STORIES_ALLOWLIST="", COURSE_STORIES_MEDIA_URL="https://media.test")
CLOSED = SimpleNamespace(COURSE_STORIES_ENABLED=False, COURSE_STORIES_ALLOWLIST="")


def ago(**kwargs):
    return datetime.now(timezone.utc) - timedelta(**kwargs)


class FeedbackRules:
    """The same cases on SQLite and on PostgreSQL (tests/test_story_series_postgres.py)."""

    async def seed(self):
        self.owner, self.settings = ALI, SimpleNamespace(**vars(OPEN))
        async with self.sessions() as db:
            for key in (ALI, BEK, SAM):
                db.add(User(id=key, telegram_id=1000 + key, full_name="Synthetic", level="hsk1", language="uz",
                            status="free", created_at=ago(days=30), last_active_at=ago(minutes=1)))
            await db.commit()

        async def signed_in(_service, _token):
            async with self.sessions() as db:
                return SimpleNamespace(user=await db.get(User, self.owner))
        patcher = patch.object(DesktopAuthService, "authenticate", signed_in)
        patcher.start()
        self.addCleanup(patcher.stop)
        app = FastAPI()
        app.include_router(create_android_features_router(session_factory=self.sessions, settings_obj=self.settings))
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="https://android.test")
        self.addAsyncCleanup(self.client.aclose)

    async def watched(self, *, user=ALI, parts=3, finished=None, when=None, platform="android"):
        when = when or ago(minutes=1)
        async with self.sessions() as db:
            for part in range(1, parts + 1):
                db.add(StoryPartProgress(user_id=user, series="fire", part=part, platform=platform, day=when.date(),
                                         check_word="火", started_at=when - timedelta(minutes=parts - part),
                                         finished_at=when if part <= (parts if finished is None else finished) else None))
            await db.commit()

    async def change(self, model, key, **values):
        async with self.sessions() as db:
            row = await db.get(model, key)
            for name, value in values.items():
                setattr(row, name, value)
            await db.commit()

    async def practised(self, user=ALI):
        async with self.sessions() as db:
            db.add(CourseMiniAppEvent(user_id=user, event_name="training_completed", source="android", level="hsk1"))
            await db.commit()

    async def ask(self, kind="stories", topics=("stories",)):
        reply = await self.client.post("/api/v3/android/feedback/prepare", headers={"Authorization": "Bearer x"},
                                       json={"context": {"kind": kind, "level": "hsk1"}, "topics": list(topics)})
        return reply.json()["ordinary"] if reply.status_code == 200 else reply.status_code

    async def answer(self, prompt, **values):
        body = {"feedback_id": prompt["feedback_id"], "liked_code": "story", "disliked_code": "fast", **values}
        return (await self.client.post("/api/v3/android/feedback/submit", headers={"Authorization": "Bearer x"}, json={
            key: value for key, value in body.items() if value is not None})).status_code

    async def records(self):
        async with self.sessions() as db:
            return (await db.execute(select(BotFeedback).order_by(BotFeedback.id))).scalars().all()

    # The apps ask in the dialog they have.

    async def test_leaving_lenta_asks_after_three_parts_and_not_before(self):
        self.assertEqual(await self.ask(), 409)  # never opened a part
        await self.watched(parts=3, finished=2)
        self.assertIsNone(await self.ask())
        self.assertEqual(await self.records(), [])  # and nothing ordinary is asked in its place
        await self.change(StoryPartProgress, (ALI, "fire", 3), finished_at=ago(minutes=1))
        prompt = await self.ask()
        self.assertEqual((prompt["topic"], prompt["paid"]), ("stories", False))
        self.assertEqual(prompt["questions"], {"liked": "Lentada sizga nima ko‘proq yoqdi?", "disliked": "Lentada nima noqulay bo‘ldi?"})
        self.assertEqual([one["code"] for one in prompt["choices"]["liked"]], list(TOPIC_LIKED["stories"]))
        self.assertEqual([one["code"] for one in prompt["choices"]["disliked"]], list(TOPIC_DISLIKED["stories"]))
        self.assertIn("30", prompt["reward_hint"])

    async def test_whoever_tried_it_and_left_is_asked_the_next_day_at_any_calm_moment(self):
        await self.watched(parts=1, finished=0, when=ago(hours=20))
        await self.practised()
        self.assertNotIn("topic", await self.ask("practice"))  # the ordinary question of today
        await self.change(StoryPartProgress, (ALI, "fire", 1), started_at=ago(hours=30))
        await self.change(BotFeedback, 1, prompted_at=ago(hours=25))
        self.assertEqual((await self.ask("practice"))["topic"], "stories")

    async def test_an_app_that_does_not_know_the_question_gets_the_ordinary_one(self):
        await self.watched()
        await self.practised()
        self.assertNotIn("topic", await self.ask("practice", topics=()))

    async def test_a_forgotten_lenta_and_a_closed_one_are_not_asked_about(self):
        await self.watched(when=ago(days=15))
        self.assertIsNone(await self.ask())
        await self.change(StoryPartProgress, (ALI, "fire", 3), started_at=ago(hours=1))
        await self.change(StoryPartProgress, (ALI, "fire", 2), started_at=ago(days=2))
        vars(self.settings).update(vars(CLOSED))
        self.assertIsNone(await self.ask())
        self.settings.COURSE_STORIES_ALLOWLIST = str(ALI)
        self.assertIsNone(await self.ask())  # two parts of the last days, today
        await self.change(StoryPartProgress, (ALI, "fire", 1), started_at=ago(days=2))
        self.assertIsNotNone(await self.ask())

    async def test_one_question_a_day_twice_at_most_and_one_answer_for_good(self):
        await self.watched()
        await self.practised()
        first = await self.ask()
        self.assertIsNone(await self.ask())
        self.assertIsNone(await self.ask("practice"))  # nor the ordinary one on the same day
        await self.change(BotFeedback, first["feedback_id"], prompted_at=ago(hours=25))
        self.assertEqual((await self.ask())["feedback_id"], first["feedback_id"])
        await self.change(BotFeedback, first["feedback_id"], prompted_at=ago(hours=25))
        self.assertIsNone(await self.ask())
        self.assertNotIn("topic", await self.ask("practice"))  # the ordinary flow goes on as before

    async def test_the_answer_is_kept_with_its_topic_and_rewarded_once(self):
        await self.watched()
        prompt = await self.ask()
        for wrong in ({"liked_code": "course"}, {"disliked_code": "price"}, {"disliked_code": "other"}, {"liked_code": None},
                      {"liked_sub_code": "daily"}, {"disliked_detail_text": "x"}, {"paid_code": "worth"}):
            self.assertEqual(await self.answer(prompt, **wrong), 422, wrong)
        self.assertEqual(await self.answer(prompt, disliked_code="other", disliked_detail_text=" Sariq matn "), 200)
        self.assertEqual(await self.answer(prompt), 409)
        row, = await self.records()
        self.assertEqual((row.topic, row.status, row.liked_code, row.liked_text, row.disliked_code, row.disliked_text, row.submitted_platform),
                         ("stories", "completed", "stories_story", "🎬 Voqeasi qiziq", "stories_other", "Sariq matn", "android"))
        self.assertIsNotNone(row.reward_granted_at)
        self.assertIsNone(row.price_offer_due_at)
        await self.change(BotFeedback, row.id, prompted_at=ago(days=20))
        self.assertIsNone(await self.ask())
        await self.practised()
        self.assertNotIn("topic", await self.ask("practice"))  # it does not use up the month of the ordinary one

    async def test_a_paying_learner_says_what_is_bad_too(self):
        await self.change(User, ALI, status="active", payment_status="approved", end_date=ago(days=-30))
        await self.watched()
        prompt = await self.ask()
        self.assertEqual((prompt["paid"], prompt["reward_hint"]), (False, None))
        self.assertNotIn("limits", [one["code"] for one in prompt["choices"]["disliked"]])
        self.assertEqual(await self.answer(prompt, disliked_code="limits"), 422)
        self.assertEqual(await self.answer(prompt, disliked_code="none"), 200)
        self.assertIsNone((await self.records())[0].reward_granted_at)

    # Telegram hears it where it hears every feedback: in the bot chat.

    async def write(self, settings=None):
        bot = SimpleNamespace(send_message=AsyncMock(return_value=SimpleNamespace(message_id=77)))
        async with self.sessions() as db:
            await bot_feedback_service.BotFeedbackService(db).send_due_story_questions(bot, settings or self.settings)
        return {call.kwargs["chat_id"]: call.kwargs for call in bot.send_message.await_args_list}

    async def test_the_bot_writes_to_those_who_watch_in_telegram_when_they_have_stopped(self):
        await self.watched(platform="telegram", when=ago(minutes=5))
        await self.watched(user=BEK, platform="iphone_pwa", when=ago(minutes=30))
        self.assertEqual(await self.write(), {})  # Ali is still watching, Bek has the dialog of the app
        for part in (1, 2, 3):
            await self.change(StoryPartProgress, (ALI, "fire", part), started_at=ago(minutes=20 + part))
        self.assertEqual(await self.write(CLOSED), {})
        sent = await self.write()
        self.assertEqual(list(sent), [1000 + ALI])
        self.assertIn("Lentada sizga nima ko‘proq yoqdi?", sent[1000 + ALI]["text"])
        self.assertEqual(await self.write(), {})  # one a day
        await self.change(BotFeedback, 1, prompted_at=ago(hours=25))
        self.assertEqual(list(await self.write()), [1000 + ALI])
        await self.change(BotFeedback, 1, prompted_at=ago(hours=25))
        self.assertEqual(await self.write(), {})  # and never a third time

    async def test_the_ordinary_prompt_of_the_bot_waits_a_day(self):
        await self.watched(platform="telegram", when=ago(minutes=20))
        await self.write()
        bot = SimpleNamespace(send_message=AsyncMock(return_value=SimpleNamespace(message_id=78)))
        async with self.sessions() as db:
            await bot_feedback_service.BotFeedbackService(db).send_due_feedback_requests(bot)
        self.assertEqual(sorted(call.kwargs["chat_id"] for call in bot.send_message.await_args_list), [1000 + BEK, 1000 + SAM])

    async def press(self, data, *, text=None):
        """One tap or one message in the bot chat; returns the text and buttons the learner sees next."""
        message = SimpleNamespace(message_id=77, text=text, answer=AsyncMock(), chat=SimpleNamespace(id=1000 + ALI), delete=AsyncMock(),
                                  edit_text=AsyncMock(), from_user=SimpleNamespace(id=1000 + ALI), bot=SimpleNamespace(edit_message_text=AsyncMock()))
        async with self.sessions() as db:
            if text is None:
                tap = SimpleNamespace(data=data, from_user=message.from_user, message=message, answer=AsyncMock(), bot=message.bot)
                await chat.feedback_callback_handler(tap, self.memory, db)
                shown = message.edit_text.await_args
                return None if shown is None else (shown.args[0], shown.kwargs["reply_markup"])
            await chat.feedback_other_text_handler(message, self.memory, db)
            shown = message.bot.edit_message_text.await_args.kwargs
            return shown["text"], shown["reply_markup"]

    async def test_the_two_questions_in_the_bot_chat(self):
        kept = {}
        self.memory = SimpleNamespace(set_state=AsyncMock(), clear=AsyncMock(side_effect=lambda: kept.clear()),
                                      update_data=AsyncMock(side_effect=lambda **data: kept.update(data)),
                                      get_data=AsyncMock(side_effect=lambda: dict(kept)))
        told = patch.object(AdminNotifyService, "notify_bot_feedback", AsyncMock())
        told.start()
        self.addCleanup(told.stop)
        await self.watched(platform="telegram", when=ago(minutes=20))
        buttons = (await self.write())[1000 + ALI]["reply_markup"].inline_keyboard
        self.assertEqual([row[0].callback_data for row in buttons], [f"fb:1:like:{code}" for code in TOPIC_LIKED["stories"]])
        self.assertIsNone(await self.press("fb:1:like:course"))  # not an answer of this question
        self.assertIsNone(await self.press("fb:1:paid:worth"))
        await self.press("fb:1:like:other")
        text, keyboard = await self.press(None, text="Rasmlari")
        self.assertIn("Lentada nima noqulay bo‘ldi?", text)
        self.assertEqual([row[0].callback_data for row in keyboard.inline_keyboard], [f"fb:1:dislike:{code}" for code in TOPIC_DISLIKED["stories"]])
        await self.press("fb:1:dislike:few")
        row, = await self.records()
        self.assertEqual((row.status, row.liked_code, row.liked_text, row.disliked_code, row.submitted_platform),
                         ("completed", "stories_other", "Rasmlari", "stories_few", "telegram_bot"))
        self.assertIsNotNone(row.reward_granted_at)

    async def test_the_old_numbers_of_the_bot_leave_answers_about_lenta_out(self):
        async with self.sessions() as db:
            for topic, liked, disliked in ((None, "course", "price"), ("stories", "stories_story", "stories_other")):
                db.add(BotFeedback(user_id=ALI, language="uz", topic=topic, status="completed", liked_code=liked,
                                   disliked_code=disliked, disliked_text="...", completed_at=ago(days=1)))
            await db.commit()
        told, callback = AsyncMock(), SimpleNamespace(from_user=SimpleNamespace(id=1), answer=AsyncMock())
        with patch.object(admin, "_is_admin", return_value=True), patch.object(admin, "_edit_callback_message", told):
            async with self.sessions() as db:
                await admin.admin_feedback_stats_callback(callback, db)
        text = told.await_args.args[1]
        for line in ("Jami yakunlangan: <b>1</b>", "Kamchilik yozgan jami: <b>1</b>", "Matnli izoh: <b>1</b>", "Obuna narxi baland: <b>1</b>"):
            self.assertIn(line, text)


class StoryFeedbackTests(FeedbackRules, unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
        self.addAsyncCleanup(self.engine.dispose)
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        await self.seed()


if __name__ == "__main__":
    unittest.main()
