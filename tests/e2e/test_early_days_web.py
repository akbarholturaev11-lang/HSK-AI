"""The left first lesson and the goal for the new year on both learner web hosts.

The real page with a mocked server (openspec/changes/early-days-retention, R2 and R3).
The same steps run in the Telegram Mini App and in the PWA. No account data, no
production request. `EARLY_DAYS_REVIEW_DIR` keeps the screenshots.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tests.e2e.test_course_quests_web import ORIGIN, PATHS, STATIC, Web, browser  # noqa: F401

HOSTS, LANGS = ("telegram", "pwa"), ("uz", "ru", "tj")
DAY = "2026-12-28"
LEFT, PLAN = f"first-lesson:{DAY}", "year-goal:2027"
STARTER = {"id": "starter0_hsk1", "version": 1, "completed": False}
COURSE = json.loads((Path(__file__).resolve().parents[2] / "localization/ui/uz/course.json").read_text(encoding="utf-8"))["messages"]
TITLES = {"uz": "Davom etamizmi?", "ru": "Продолжим?", "tj": "Идома медиҳем?"}
GOALS = {"uz": "2027-yil uchun maqsad?", "ru": "Цель на 2027 год?", "tj": "Мақсади соли 2027?"}
CARDS = {"uz": "2027-yilda kuniga 10 daqiqa xitoy tili", "ru": "10 минут китайского в день в 2027 году",
         "tj": "Соли 2027: ҳар рӯз 10 дақиқа забони чинӣ"}


def left(*rows, starter=False, lesson=1):
    moment = {"kind": "first_lesson", "key": LEFT, "starter": starter, "choices": [{"action": "done"}, *rows]}
    return moment if starter else {**moment, "lesson": lesson}


EASIER, HARDER = {"action": "easier", "level": "hsk1"}, {"action": "harder", "levels": ["hsk3", "hsk4"]}
ALL = left(EASIER, HARDER)
BEGINNER = left({"action": "harder", "levels": ["hsk1", "hsk2"]}, starter=True)
GOAL = {"kind": "year_goal", "key": PLAN, "year": 2027, "current": 10, "choices": [5, 10, 15, 20, 30]}


class Early(Web):
    """One course page whose map has one moment of the course home."""

    def __init__(self, browser, host, moment, *, level="hsk2", query="", starter=None, wait=True, lang="uz", width=390,
                 motion="reduce"):
        self.moment, self.level, self.query, self.starter = moment, level, query, starter
        self.sent, self.switched, self.foundations = [], [], []
        self.save, self.refused, self.completed = "ok", None, 0
        self.host, self.lang, self.asset, self.errors, self.assets, self.maps, self.map_fails = host, lang, True, [], [], 0, False
        self.page = page = browser.new_page(
            viewport={"width": width, "height": 568 if width == 320 else 844}, is_mobile=True, has_touch=True,
            reduced_motion=motion, device_scale_factor=int(os.getenv("EARLY_DAYS_REVIEW_SCALE", "1")))
        page.set_default_timeout(15000)
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.add_init_script("window.started = []; navigator.share = d => { window.shared = d; return Promise.resolve(); };")
        page.route("**/*", self.serve)
        page.goto(f"{ORIGIN}{PATHS[host]}?lang={lang}{self.query}", wait_until="domcontentloaded")
        page.wait_for_function("() => typeof MAP !== 'undefined' && MAP && MAP.units")
        # What a lesson does after its start is not the subject here.
        page.evaluate("() => { startLesson = index => { started.push(allLessons()[index].n) } }")
        if wait:
            page.locator("#sheet.on .hm-ask").wait_for()

    def map(self):
        payload = json.loads((STATIC / f"course_v3_data/{self.level}.json").read_text(encoding="utf-8"))
        payload.update(ok=True, authenticated=True, level=self.level, user={
            "name": "Learner", "avatar": "L", "language": self.lang, "is_paid": False, "state": "FREE",
            "onboarding_completed": True})
        payload["progress"] = {**payload.get("progress", {}), "xp": 0, "streak": 0, "completed": self.completed, "daily_xp": 0,
                               "local_date": DAY, "week_start": DAY, "moment": self.moment}
        payload["study_setup"] = {"daily_minutes": 10, "daily_goal_xp": 40, "preferred_focus": "course", "goal_chosen": True}
        if self.starter:
            payload["foundation"] = self.starter
        return payload

    def serve(self, route):
        url = urlsplit(route.request.url)
        path = url.path.replace("/api/v3/pwa/", "/api/v3/")
        body = lambda: {k: v for k, v in json.loads(route.request.post_data or "{}").items() if k != "initData"}  # noqa: E731
        owner = {"X-HSK-PWA-User-ID": "31"}
        if url.path.startswith("/api/v3/") and path in ("/api/v3/preferences", "/api/v3/course-tracks/switch", "/api/v3/lesson/foundation"):
            assert ("/pwa/" in url.path) == (self.host == "pwa")
        if path == "/api/v3/preferences":
            sent = body()
            self.sent.append(sent)
            if self.save != "ok" and "daily_minutes" in sent:
                route.abort() if self.save == "offline" else route.fulfill(status=503, json={"ok": False})
                return
            route.fulfill(headers=owner, json={"ok": True, "profile": {"daily_minutes": sent.get("daily_minutes", 10), "daily_goal_xp": 40}})
        elif path == "/api/v3/course-tracks":
            route.fulfill(headers=owner, json={"ok": True, **self.tracks()})
        elif path == "/api/v3/course-tracks/switch":
            asked = body()
            self.switched.append(asked)
            if self.refused:
                route.fulfill(status=409, headers=owner, json={"ok": False, "error": self.refused})
                return
            self.level, self.moment = asked["level"], None
            route.fulfill(headers=owner, json={"ok": True, **self.tracks(), "active_level": self.level})
        elif path == "/api/v3/lesson/foundation":
            self.foundations.append(url.path)
            route.fulfill(headers=owner, json={"ok": True, "foundation": FOUNDATION})
        else:
            super().serve(route)

    def tracks(self):
        return {"active_track": "hsk20", "tracks": {
            "hsk20": {"level": self.level}, "hsk30": {"level": None, "live_levels": [], "access": {"allowed": False, "feature_enabled": False}}}}

    # ---- steps
    def text(self, selector):
        return " ".join(self.page.locator(selector).first.inner_text().split())

    def answer(self, action):
        self.page.locator(f'.hm-row[data-answer="{action}"]').click()

    def reports(self):
        return [s["moment"]["action"] for s in self.sent if "moment" in s]

    def said(self, *actions):
        """Exactly these reports came, in this order, and nothing after them."""
        self.page.wait_for_timeout(250)
        assert self.reports() == list(actions)

    def gone(self):
        self.page.wait_for_function("!document.querySelector('#sheet.on')")

    def quiet(self, ms=1300):
        self.page.wait_for_timeout(ms)
        assert self.page.locator(".hm-ask").count() == 0 or not self.page.locator("#sheet.on").count()

    def shot(self, name):
        folder = os.getenv("EARLY_DAYS_REVIEW_DIR")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            self.page.wait_for_timeout(150)
            self.page.screenshot(path=str(Path(folder) / f"{name}-{self.host}-{self.lang}-{self.page.viewport_size['width']}.png"))


def _foundation():
    lesson = STATIC / "course_v3_data" / "hsk1" / "lesson_01.json"
    return json.loads(lesson.read_text(encoding="utf-8"))["foundation"]


FOUNDATION = _foundation()


@pytest.fixture(params=HOSTS)
def early(request, browser):  # noqa: F811
    made = []

    def make(moment, **options):
        made.append(Early(browser, request.param, moment, **options))
        return made[-1]

    yield make
    for item in made:
        assert item.errors == []
        item.page.close()


def fits(page, root="#sheet .si"):
    """Nothing is wider than its box, cut off or under another control, and every control can be tapped."""
    return page.evaluate("""root => { const box = document.querySelector(root), out = [];
      for (const e of [box, ...box.querySelectorAll('*')]) {
        if (e.closest('svg') || e.closest('.mo-st-hero')) continue;
        const r = e.getBoundingClientRect(); if (!r.width) continue;
        if (r.left < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1 || e.scrollWidth > e.clientWidth + 2) out.push(e.className || e.tagName);
        if (e.tagName === 'BUTTON' && r.height < 44) out.push('low:' + e.className);
      }
      if (box.scrollHeight > box.clientHeight + 1) out.push('scrolls');
      return out; }""", root)


# ---------- closed

def test_without_the_moment_the_page_is_what_it_was(early):
    web = early(None, level="hsk1", starter={**STARTER, "required": True, "status": "required"}, wait=False)
    web.page.locator("#flow.on").wait_for()
    assert len(web.foundations) == 1 and web.sent == [] and web.page.locator(".hm-ask").count() == 0


# ---------- R2: the question on the return

@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", (320, 390))
def test_the_question_has_only_the_rows_the_server_sent(early, lang, width):
    web = early(ALL, lang=lang, width=width)
    page = web.page
    assert web.text(".hm-say") == TITLES[lang]
    assert page.locator(".hm-row").count() == 3 and page.locator("#sheet.on button:visible").count() == 3
    assert page.locator(".hm-row small").all_inner_texts() == ["HSK 1"]
    assert page.locator('.hm-ask svg[class*="panda"], .hm-ask .mo-st-pd svg').count() >= 1
    assert page.evaluate("document.querySelector('#sheet').getAttribute('aria-labelledby') === document.querySelector('.hm-say').id")
    assert fits(page) == []
    web.said("shown")
    web.shot("first-lesson")
    web.answer("harder")
    page.locator("#sheet.course-choice-sheet .course-choice-option").first.wait_for()
    assert fits(page) == []
    page.wait_for_timeout(350)  # the sheet has risen
    web.shot("levels")


def test_going_on_opens_the_left_lesson(early):
    web = early(left(HARDER, lesson=1))
    assert web.page.locator(".hm-row").count() == 2
    web.answer("done")
    web.page.wait_for_function("started.length === 1")
    assert web.page.evaluate("started") == [1]
    web.said("shown", "done")
    assert web.switched == []


@pytest.mark.parametrize("answer", ("done", "close"))
def test_the_question_stands_before_starter_zero(early, answer):
    web = early(BEGINNER, level="hsk1", starter={**STARTER, "required": True, "status": "required"})
    page = web.page
    page.wait_for_timeout(1200)
    assert web.foundations == [] and not page.locator("#flow.on").count()
    if answer == "done":
        web.answer("done")
        page.locator("#flow.on").wait_for()
        assert len(web.foundations) == 1 and page.evaluate("Foundation.active && Foundation.required")
        web.said("shown", "done")
    else:
        page.keyboard.press("Escape")
        web.gone()
        web.quiet()
        assert web.foundations == [] and not page.locator("#flow.on").count()
        web.said("shown", "close")


def test_an_easier_level_is_asked_for_only_while_nothing_was_finished(early):
    web = early(ALL)
    web.answer("easier")
    web.page.wait_for_function("started.length === 1")
    assert web.switched == [{"target_track": "hsk20", "level": "hsk1", "only_if_nothing_finished": True}]
    assert web.page.evaluate("[MAP.level, started[0], document.querySelector('#sheet').classList.contains('on')]") == ["hsk1", 1, False]
    web.said("shown", "easier")


def test_the_easier_answer_on_the_first_level_is_starter_zero(early):
    web = early(left({"action": "easier", "starter": True}, HARDER), level="hsk1", starter={**STARTER, "status": "optional"})
    assert web.page.locator(".hm-row small").all_inner_texts() == [COURSE["foundation.zeroTitle"]]
    web.answer("easier")
    web.page.locator("#flow.on").wait_for()
    assert web.switched == [] and len(web.foundations) == 1
    web.said("shown", "easier")


def test_i_know_this_opens_the_level_sheet_with_those_levels(early):
    web = early(ALL)
    page = web.page
    web.answer("harder")
    page.locator("#sheet.course-choice-sheet .course-choice-option").first.wait_for()
    assert page.locator(".course-choice-option").all_inner_texts() == ["HSK 3", "HSK 4"]
    assert web.text(".course-choice-title") == COURSE["coursePicker.level"] and not page.locator(".course-choice-note").count()
    assert fits(page) == []
    page.locator(".course-choice-option", has_text="HSK 4").click()
    assert web.switched == []
    page.locator(".course-choice-confirm").click()
    page.wait_for_function("started.length === 1")
    assert web.switched == [{"target_track": "hsk20", "level": "hsk4", "only_if_nothing_finished": True}]
    web.said("shown", "harder")
    # The ordinary level sheet is whole again afterwards.
    page.evaluate("openCourseTrackPicker()")
    page.locator(".course-choice-note").wait_for()
    assert page.locator(".course-choice-levels .course-choice-option").count() > 2


def test_the_level_sheet_closed_without_a_choice_changes_nothing(early):
    web = early(ALL)
    web.answer("harder")
    web.page.locator("#sheet.course-choice-sheet").wait_for()
    web.page.keyboard.press("Escape")
    web.gone()
    web.said("shown", "close")
    assert web.switched == [] and web.page.evaluate("started") == []


def test_a_stale_question_opens_the_course_as_it_is(early):
    web = early(ALL)
    web.refused, web.moment, web.completed = "course_already_started", None, 1
    web.answer("easier")
    web.page.wait_for_function("MAP.progress.completed === 1")
    web.gone()
    web.quiet()
    assert len(web.switched) == 1 and web.page.evaluate("[MAP.level, started.length, SCREEN]") == ["hsk2", 0, "course"]
    web.said("shown")


@pytest.mark.parametrize("way", ("escape", "back", "outside", "swipe"))
def test_every_way_out_is_later_and_is_told_once(early, way):
    web = early(ALL)
    page = web.page
    if way == "escape":
        page.keyboard.press("Escape")
    elif way == "back":
        page.evaluate("history.back()")
    elif way == "outside":
        page.mouse.click(195, 30)
    else:
        page.evaluate("""() => { const at = x => ({touches: [{clientX: x, clientY: 600}], target: document.querySelector('.hm-ask'), cancelable: true, preventDefault() {}});
          NavBack.start(at(18)); [60, 160, 300].forEach(x => NavBack.move(at(x))); NavBack.end(); }""")
    web.gone()
    page.evaluate("renderAll()")
    web.quiet()
    web.said("shown", "close")
    assert page.evaluate("started") == [] and page.evaluate("SCREEN") == "course"


@pytest.mark.parametrize("query", ("&lesson=1", "&resume=1", "&tab=mashq", "&notice=1", "&quests=1", "&friend=0a1b2c3d", "&tour=1", "&challenge_id=5"))
def test_whoever_came_for_something_is_not_asked(early, query):
    web = early(ALL, query=query, wait=False)
    web.page.wait_for_timeout(1500)
    web.page.evaluate("() => { App.closeSheet(); App.show('course'); MAP = {...MAP}; renderAll(); }")
    web.quiet()
    assert "shown" not in web.reports()


def test_not_over_another_window_and_not_right_after_a_lesson(early):
    """The map has its turn once, when it arrives; the next map brings the question again."""
    web = early(None, wait=False)
    page = web.page
    page.wait_for_timeout(300)
    page.evaluate("moment => { App.openSheet('<h2>Boshqa oyna</h2>'); MAP = {...MAP, progress: {...MAP.progress, moment}}; renderAll(); }", ALL)
    page.wait_for_timeout(1200)
    page.evaluate("() => { App.closeSheet(); renderAll(); }")
    web.quiet()
    page.evaluate("() => { MAP = {...MAP}; renderAll(); }")
    page.locator("#sheet.on .hm-ask").wait_for()
    web.said("shown")


# ---------- R3: the goal for the year

@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", (320, 390))
def test_the_promise_is_saved_with_the_minutes_and_shown_as_a_card(early, lang, width):
    web = early(GOAL, lang=lang, width=width)
    page = web.page
    assert web.text(".hm-say") == GOALS[lang]
    assert [t.split()[0] for t in page.locator(".hm-min").all_inner_texts()] == ["5", "10", "15", "20", "30"]
    assert page.locator('.hm-min[aria-checked="true"]').get_attribute("data-min") == "10"
    assert fits(page) == []
    web.shot("year-goal")
    page.locator(".hm-main").click()
    page.locator(".hm-card").wait_for()
    assert web.sent[1] == {"moment": {"key": PLAN, "action": "goal"}, "daily_minutes": 10}
    assert web.text(".hm-card") == CARDS[lang] and fits(page) == []
    web.shot("year-promise")
    page.locator(".hm-share").click()
    assert page.evaluate("shared.text") == CARDS[lang]
    page.locator(".hm-main").click()
    web.gone()
    web.said("shown", "goal", "share")


def test_another_number_becomes_the_promise(early):
    web = early(GOAL)
    web.page.locator('.hm-min[data-min="20"]').click()
    assert web.page.locator('.hm-min[aria-checked="true"]').count() == 1
    web.page.locator(".hm-main").click()
    web.page.locator(".hm-card").wait_for()
    assert "20" in web.text(".hm-card") and web.page.evaluate("MAP.study_setup.daily_minutes") == 20
    assert web.sent[1]["daily_minutes"] == 20


@pytest.mark.parametrize("failure", ("offline", "refused"))
def test_a_promise_that_was_not_saved_is_not_shown_as_made(early, failure):
    web = early(GOAL)
    page = web.page
    web.save = failure
    page.locator(".hm-main").click()
    page.wait_for_function("document.querySelector('.hm-err').textContent")
    assert page.locator(".hm-card").count() == 0 and page.locator(".hm-main").is_enabled() and fits(page) == []
    web.shot("year-goal-failed")
    web.save = "ok"
    page.locator(".hm-main").click()
    page.locator(".hm-card").wait_for()
    web.said("shown", "goal", "goal")


@pytest.mark.parametrize("way", ("button", "back"))
def test_later_is_told_once(early, way):
    web = early(GOAL)
    if way == "button":
        web.page.locator(".hm-later").click()
    else:
        web.page.evaluate("NavBack.goBack()")
    web.gone()
    web.page.evaluate("() => { MAP = {...MAP}; renderAll(); }")
    web.quiet()
    web.said("shown", "close")


def test_the_goal_waits_for_another_opening_after_another_moment(early):
    """The year in review first; the goal comes with the next opening of the course."""
    web = early({"kind": "goal_reached", "key": f"goal-reached:{DAY}:7", "streak": 7}, wait=False)
    page = web.page
    page.locator("#levelup.on.mo-mode").wait_for()
    page.evaluate("() => { document.querySelector('#levelup').classList.remove('on'); HSKMoments.kit.finish(null); }")
    page.evaluate("moment => { MAP = {...MAP, progress: {...MAP.progress, moment}}; renderAll(); }", GOAL)
    web.quiet()
    web.moment = GOAL
    page.reload(wait_until="domcontentloaded")
    page.locator("#sheet.on .hm-ask").wait_for()


def test_the_panda_stands_still_when_motion_is_reduced(early):
    for motion, moving in (("reduce", False), ("no-preference", True)):
        web = early(ALL, motion=motion)
        names = web.page.evaluate("""() => ['.hm-say', '.mo-st-pd', '.mo-st-rays'].map(s => getComputedStyle(document.querySelector('.hm-ask ' + s)).animationName)""")
        assert all((name != "none") == moving for name in names), names
        assert web.page.evaluate("getComputedStyle(document.querySelector('.hm-say')).opacity") in ("0", "1") if moving else "1"
