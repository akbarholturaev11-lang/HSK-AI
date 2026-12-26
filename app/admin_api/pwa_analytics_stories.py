"""Lenta for the owner, from `story_part_progress` itself: do learners finish, continue and come back."""
from datetime import timedelta

from sqlalchemy import and_, func, select
from sqlalchemy.orm import aliased

from app.admin_api.pwa_analytics_learning import ratio
from app.admin_api.pwa_metrics import _window
from app.db.models.course_miniapp_event import CourseMiniAppEvent as Event
from app.db.models.story_series import StoryPartProgress as Row
from app.services import story_content
from app.services.miniapp_hint_service import CHANGE_HINT_STORIES, HINT_DEDUPE_PREFIX, HINT_EVENT_NAME
from app.services.practice_section_opens import EVENT_NAME as OPENED, SOURCES as OPENED_FROM

PLATFORMS = ('telegram', 'iphone_pwa', 'android')
SERIES_LIMIT = 20
# The clients as the record of a seen window names them (`MiniAppHintService.dismiss`).
SEEN_ON = {'telegram': 'course_v3', 'iphone_pwa': 'course_v3_pwa', 'android': 'android'}


async def stories_metrics(db, *, since, now, platform=None):
    """Parts started in the period and what became of them, for all clients or for one.

    A part belongs to the client it was started on. Counts only: no learner and
    no word leaves the queries. None before the first part, never a made-up zero.
    """
    mine = () if platform is None else (Row.platform == platform,)
    if await db.scalar(select(Row.user_id).where(Row.started_at <= now, *mine).limit(1)) is None:
        return None
    period = (*_window(Row.started_at, since, now), *mine)
    answered = Row.correct.is_not(None)
    counts = (func.count(func.distinct(Row.user_id)), func.count(), func.count(Row.finished_at),
              func.count().filter(answered), func.count().filter(and_(answered, Row.correct)))

    def told(learners, started, finished, answers, right):
        return {'learners': learners, 'started': started, 'finished': finished,
                'finish_percent': ratio(finished, started), 'answers': answers, 'right_percent': ratio(right, answers)}

    everybody = told(*(await db.execute(select(*counts).where(*period))).one())
    clients = {row[0]: told(*row[1:]) for row in (await db.execute(
        select(Row.platform, *counts).where(*period).group_by(Row.platform))).all()}

    # The first part decides: was it watched to the end, and did the second one follow?
    following = aliased(Row)
    first = (await db.execute(
        select(Row.series, func.count().label('started'), func.count(Row.finished_at),
               func.count(following.user_id).filter(Row.finished_at.is_not(None)))
        .outerjoin(following, and_(following.user_id == Row.user_id, following.series == Row.series,
                                   following.part == 2, following.started_at <= now))
        .where(Row.part == 1, *period).group_by(Row.series)
        .order_by(func.count().desc(), Row.series))).all()
    started, finished, continued = (sum(row[index] for row in first) for index in (1, 2, 3))

    # The learner's first day in Lenta and the next day with a new part.
    # A calendar day is over in every time zone after two.
    days = (select(Row.user_id, func.min(Row.day).label('day')).where(Row.started_at <= now, *mine)
            .group_by(Row.user_id).subquery())
    later = (select(func.min(Row.day)).where(Row.user_id == days.c.user_id, Row.day > days.c.day, *mine)
             .correlate(days).scalar_subquery().label('later'))
    cohort = [days.c.day <= (now - timedelta(days=2)).date(), *([days.c.day >= since.date()] if since else [])]
    pairs = select(days.c.day, later).where(*cohort).subquery()
    came = (await db.execute(
        select(pairs.c.day, pairs.c.later, func.count()).group_by(pairs.c.day, pairs.c.later))).all()
    eligible = sum(learners for *_, learners in came)
    returned = sum(learners for day, again, learners in came if again == day + timedelta(days=1))
    titles = {one.id: one.zh for one in story_content.published()}

    # The window «new section», shown once, and the learners who opened Lenta with its button: nothing
    # else on the course home opens it, the tab says `tab`.
    async def people(*which):
        return await db.scalar(select(func.count(func.distinct(Event.user_id))).where(
            *which, *_window(Event.created_at, since, now))) or 0

    clients_of = (lambda names: list(names.values()) if platform is None else [names.get(platform)])
    seen = await people(Event.event_name == HINT_EVENT_NAME, Event.source.in_(clients_of(SEEN_ON)),
                        Event.dedupe_key.startswith(f'{HINT_DEDUPE_PREFIX}{CHANGE_HINT_STORIES}:', autoescape=True))
    tried = await people(Event.event_name == OPENED, Event.source.in_(clients_of(OPENED_FROM)),
                         Event.payload_json == '{"section":"stories","entry":"course"}')
    return {
        **everybody,
        'first_part': {'started': started, 'finished': finished, 'percent': ratio(finished, started),
                       'continued': continued, 'continue_percent': ratio(continued, finished)},
        'next_day': {'eligible': eligible, 'returned': returned, 'percent': ratio(returned, eligible)},
        'window': {'seen': seen, 'opened': tried, 'percent': ratio(tried, seen)},
        'by_platform': [{'key': key, **clients[key]} for key in PLATFORMS if key in clients],
        'by_series': [{'title': titles.get(series, series), 'started': begun,
                       'finish_percent': ratio(ended, begun), 'continue_percent': ratio(onward, ended)}
                      for series, begun, ended, onward in first[:SERIES_LIMIT]],
    }
