"""The steps between the lessons and the video of the daily plan on both learner web hosts, with the real page and
a mocked server (openspec/changes/course-path-steps). `QUESTS_REVIEW_DIR` keeps the screenshots."""
import json

import pytest

from tests.e2e import test_training_hub_web as hub
from tests.e2e.test_course_quests_web import STATIC, browser  # noqa: F401

# HSK 2: every lesson here has five parts, and eight parts are done.
STEPS = [{"after": 2, "kind": "recognition", "state": "done"}, {"after": 4, "kind": "story", "state": "done"},
         {"after": 7, "kind": "pronunciation", "state": "open"}, {"after": 9, "kind": "story", "state": "next"},
         {"after": 12, "kind": "mistakes", "state": "next"}, {"after": 14, "kind": "story", "state": "next"},
         {"after": 15, "kind": "voice", "state": "next"}]
CLOSE = "RESOURCE.closePracticeFrame(document.querySelector('#pwa-practice-layer iframe').contentWindow)"
PLAN = (("continue_lesson", None, True), ("story", None, False), ("skill_drill", "characters", False))
WORDS = {"uz": ["Ieroglif", "Lenta", "Talaffuz", "Lenta", "Xatolar", "Lenta", "Suhbat"],
         "ru": ["Иероглифы", "Лента", "Произношение", "Лента", "Ошибки", "Лента", "Диалог"],
         "tj": ["Ҳарфҳо", "Лента", "Талаффуз", "Лента", "Хатоҳо", "Лента", "Гуфтугӯ"]}
VIEW = """() => [...document.querySelectorAll('#s-course .node')].map(n => n.classList.contains('step')
    ? [...n.classList].slice(2).join(' ') : Number(n.dataset.lessonOrder) || n.classList[1])"""
LABELS = "() => [...document.querySelectorAll('#s-course .node.step')].map(n => n.parentNode.querySelector('.nlabel').textContent)"


class Path(hub.Course):
    def __init__(self, browser, host, *, steps=STEPS, completed=8, **kwargs):  # noqa: F811
        self.steps, self.completed = steps, completed
        super().__init__(browser, host, **{"level": "hsk2", "plan": PLAN, **kwargs})

    def map(self):
        payload = super().map()
        payload["units"] = json.loads((STATIC / f"course_v3_data/{self.level}.json").read_text(encoding="utf-8"))["units"]
        for unit in payload["units"]:
            for lesson in unit["lessons"]:
                lesson["status"] = "done" if lesson["n"] <= self.completed else "current" if lesson["n"] == self.completed + 1 else "locked"
            unit["status"] = "locked" if all(one["status"] == "locked" for one in unit["lessons"]) else "active"
        if self.steps is not None:
            payload["path_steps"] = self.steps
        return payload

    def step(self, place):
        return self.page.locator("#s-course .node.step").nth(place)


@pytest.fixture(params=list(hub.quests.PATHS))
def path(request, browser):  # noqa: F811
    made = []

    def make(**kwargs):
        made.append(Path(browser, request.param, **kwargs))
        return made[-1]

    yield make
    for item in made:
        assert item.errors == []
        item.close()


@pytest.mark.parametrize("lang", list(WORDS))
def test_the_steps_stand_between_the_lessons(path, lang):
    it = path(lang=lang)
    assert it.page.evaluate(VIEW)[:22] == [
        1, 2, "recognition done", 3, 4, "story done", 5, 6, 7, "pronunciation open", 8, 9, "story next", 10,
        11, 12, "mistakes next", 13, 14, "story next", 15, "voice next"]
    assert it.page.evaluate(LABELS) == WORDS[lang]
    assert it.page.locator(".node.current").count() == 1 and it.page.locator(".node.current").get_attribute("data-lesson-order") == "9"
    it.shot(f"path-{lang}")


@pytest.mark.parametrize("width", [320, 390])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_a_step_is_smaller_than_a_lesson_and_fits(path, width, theme):
    it = path(lang="ru", width=width, theme=theme)
    page = it.page
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    sizes = page.evaluate("""() => [...document.querySelectorAll('#s-course .node')].map(n => { const r = n.getBoundingClientRect(), l = n.parentNode.getBoundingClientRect();
        return [n.classList.contains('step'), r.width, r.height, l.left, l.right] })""")
    for step, width_, height, left, right in sizes:
        assert (width_, height) == ((56, 56) if step else (64, 64)) and left >= 0 and right <= width
    it.shot(f"path-{width}-{theme}")
    page.evaluate("window.scrollTo(0, 0)")
    it.shot(f"path-top-{width}-{theme}")


def test_a_step_ahead_is_not_a_button_yet(path):
    it = path()
    assert it.step(3).is_disabled() and not it.step(2).is_disabled() and not it.step(0).is_disabled()
    assert it.step(3).get_attribute("aria-label") == "Lenta"


@pytest.mark.parametrize("place,page_of,section", [(0, "recognition", "recognition"), (2, "pronunciation", "pronunciation")])
def test_a_step_opens_the_screen_of_trenirovka_and_says_from_where(path, place, page_of, section):
    it = path()
    page = it.page
    it.step(place).click()
    frame = page.locator("#pwa-practice-layer iframe")
    frame.wait_for(state="attached")
    assert page_of in frame.get_attribute("src")
    page.wait_for_function("() => document.querySelector('#pwa-practice-layer')")
    assert it.opened_sections == [(section, "path")]
    maps = it.maps
    page.evaluate(CLOSE)
    page.wait_for_function("() => !document.querySelector('#pwa-practice-layer')")
    page.wait_for_timeout(300)
    assert it.maps > maps, "what was done is asked at once"
    # From anywhere else the same screen is not counted as the path's.
    page.evaluate("App.openRecog()")
    page.wait_for_function("() => document.querySelector('#pwa-practice-layer')")
    page.wait_for_timeout(100)
    assert it.opened_sections[1:] == [("recognition", "course")]


@pytest.mark.parametrize("kind,section", [("voice", "voice"), ("mistakes", "mistakes")])
def test_the_call_and_the_mistakes(path, kind, section):
    it = path(steps=[{"after": 1, "kind": kind, "state": "open"}])
    it.step(0).click()
    it.page.locator("#pwa-practice-layer").wait_for(state="attached")
    assert it.opened_sections == [(section, "path")]


def test_a_video_step_opens_lenta_and_back_leads_to_the_path(path):
    it = path()
    page = it.page
    it.step(1).click()
    page.locator("#s-stories.on").wait_for()
    page.wait_for_timeout(100)
    assert it.screen() == ["stories", "s-stories", "stories"] and it.opened_sections == [("stories", "path")]
    page.evaluate("NavBack.goBack()")
    page.locator("#s-course.on .node.current").wait_for()
    assert it.screen()[0] == "course"


def test_the_done_step_comes_with_the_next_map(path):
    it = path()
    assert it.step(2).locator(".ti-check").count() == 0
    it.steps = [*STEPS[:2], {**STEPS[2], "state": "done"}, *STEPS[3:]]
    it.page.evaluate("refreshCourseProgress(true)")
    it.page.wait_for_function("() => document.querySelector('.node.step.pronunciation.done .ti-check')")


def test_only_the_step_to_do_says_that_it_is_new(path):
    it = path()
    assert it.page.evaluate("() => [...document.querySelectorAll('[data-ntag=\"path-steps\"]')].map(e => e.closest('button').className)") == [
        "node step pronunciation open"]


def test_the_video_of_the_day_is_a_task_like_the_others(path):
    it = path(lang="ru")
    page = it.page
    tasks = page.locator("#s-course .tpath .tstep")
    assert tasks.locator(".tlbl").all_inner_texts() == ["Часть 19", "Лента", "Иероглифы"]
    assert tasks.nth(1).locator("svg").count() == 1 and page.locator(".tpath .ti-player-play").count() == 0
    tasks.nth(1).locator(".tnode").click()
    page.locator("#s-stories.on").wait_for()
    it.plan = (("continue_lesson", None, True), ("story", None, True), ("skill_drill", "characters", False))
    page.evaluate("App.show('course')")
    page.wait_for_function("() => document.querySelectorAll('.tpath .tnode.done').length === 2")
    assert tasks.nth(1).locator(".ti-check").count() == 1


def test_closed_the_path_is_as_before(path):
    it = path(steps=None, plan=PLAN[:1])
    assert it.page.locator(".node.step").count() == 0 and it.page.locator("[data-ntag='path-steps']").count() == 0
    assert it.page.evaluate("() => [...document.querySelectorAll('#s-course .node[data-lesson-order]')].length") == it.page.evaluate("allLessons().length")


def test_hsk30_without_access_closes_the_exercise_and_not_the_path(path):
    it = path(level="nhsk2")
    it.step(2).click()
    it.page.wait_for_timeout(300)
    assert it.page.locator("#pwa-practice-layer").count() == 0 and it.opened_sections == []


@pytest.mark.parametrize("size", [(900, 700), (1280, 720)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_a_wide_screen_puts_the_steps_on_the_road(path, size, theme):
    it = path(lang="ru", theme=theme)
    page = it.page
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.wait_for_function("() => window.HskCourseLandscape && HskCourseLandscape.on()")
    page.wait_for_timeout(300)
    boxes = page.evaluate("""() => [...document.querySelectorAll('#s-course .path:not([hidden]) .node')].map(n => { const r = n.getBoundingClientRect();
        return [n.className, r.left, r.top, r.right, r.bottom, n.title] })""")
    seen = [box for box in boxes if "step" in box[0]]
    assert [box[5] for box in seen] == ["Произношение", "Лента"]
    assert all(box[3] - box[1] >= 44 and box[1] >= 0 and box[3] <= size[0] and box[4] <= size[1] for box in seen)
    for one in seen:
        for other in boxes:
            assert one is other or one[3] <= other[1] or other[3] <= one[1] or one[4] <= other[2] or other[4] <= one[2]
    it.shot(f"path-wide-{size[0]}-{theme}")
    page.locator("#s-course .path:not([hidden]) .node.step.pronunciation").click()
    page.locator("#pwa-practice-layer").wait_for(state="attached")
