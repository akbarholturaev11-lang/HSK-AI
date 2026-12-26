"""When the existing feedback asks about Lenta, and whom.

Nothing here is a second feedback system: the record, the two questions, the reward, the inbox and
the way to the learner (the app's dialog, or the bot chat for Telegram) are those of
`BotFeedbackService` and `ActivityFeedbackService`. This module only says who has seen enough of
Lenta to judge it. A learner answers once, and gets at most one question a day of any kind.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import and_, exists, func, or_, select

from app.db.models.bot_feedback import BotFeedback
from app.db.models.story_series import StoryPartProgress as Part
from app.db.models.user import User
from app.services import course_training_hub

TOPIC = "stories"
WATCHED = 3                      # parts watched to the end: enough to have an opinion
TRIED = timedelta(days=1)        # or Lenta was tried, and this is how long ago: whoever left says why
REMEMBERED = timedelta(days=14)  # later the learner no longer knows what it was like
CALM = timedelta(minutes=10)     # the bot does not write while the learner is still watching
ONE_A_DAY = timedelta(days=1)


def _seen_enough(now: datetime, calm: timedelta = timedelta(0)):
    last = func.max(Part.started_at)
    return (select(Part.user_id).where(Part.started_at >= now - REMEMBERED).group_by(Part.user_id)
            .having(or_(last <= now - TRIED, and_(func.count(Part.finished_at) >= WATCHED, last <= now - calm))))


async def due(session, settings_obj, user, now: datetime) -> bool:
    """This learner has Lenta and has seen enough of it."""
    return course_training_hub.is_open(settings_obj, user) and await session.scalar(
        _seen_enough(now).where(Part.user_id == user.id)) is not None


async def take(service, user, now: datetime) -> BotFeedback | None:
    """The learner's one record about Lenta if it may be asked now. The caller holds the learner's row."""
    recent = (await service.session.execute(select(BotFeedback).where(
        BotFeedback.user_id == user.id,
        or_(BotFeedback.topic == TOPIC, BotFeedback.prompted_at > now - ONE_A_DAY)))).scalars().all()
    mine = next((one for one in recent if one.topic == TOPIC), None)
    if any(one is not mine for one in recent) or (mine and (mine.status == "completed" or not service._is_prompt_due(mine, now))):
        return None
    return mine or await service.feedback_repo.create_pending(user, TOPIC)


def asked_today(now: datetime):
    """SQL: the learner of the row `users` was asked about one part of the app in the last day."""
    return exists().where(BotFeedback.user_id == User.id, BotFeedback.topic.is_not(None),
                          BotFeedback.prompted_at > now - ONE_A_DAY)


def telegram_learners(now: datetime):
    """Learners whose last part was watched in Telegram: their question goes to the bot chat, as every feedback does."""
    last = select(Part.platform).where(Part.user_id == User.id).order_by(Part.started_at.desc()).limit(1)
    closed = exists().where(BotFeedback.user_id == User.id, or_(
        and_(BotFeedback.topic == TOPIC, or_(BotFeedback.status == "completed", BotFeedback.prompt_attempts >= 2)),
        BotFeedback.prompted_at > now - ONE_A_DAY))
    return select(User).where(
        User.id.in_(_seen_enough(now, CALM)), last.scalar_subquery() == "telegram", ~closed)
