"""One product advised after a lesson, on both learner web hosts (openspec/changes/one-ad-order).

The real page and the real scenes with a mocked server. No account data, no
production request. `EARLY_DAYS_REVIEW_DIR` keeps the screenshots.
"""
from urllib.parse import parse_qs, urlsplit

import pytest

from app.services import shop_scenes
from app.services.shop_recommendation_policy import SnapshotOffer, seller_button
from tests.e2e.test_course_quests_web import browser  # noqa: F401
from tests.e2e.test_early_days_web import HOSTS, LANGS, Early

PAGES = {"laklak": "https://laklak.tj/tg/products/501", "china_preorder": "https://shop.example.test/p/cards"}
PHOTO = "https://shop.example.test/i/photo.png"
PICTURE = '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600"><rect width="600" height="600" fill="#F4B9A8"/></svg>'
TITLES = {"uz": "Ieroglif yozish daftari, katakli", "ru": "Тетрадь для прописывания иероглифов", "tj": "Дафтари машқи иероглифҳо бо хонаҳо"}
WORDS = {"uz": (("学习", "xuéxí", "o'qimoq"), ("时间", "shíjiān", "vaqt"), ("朋友", "péngyou", "do'st")),
         "ru": (("学习", "xuéxí", "учиться"), ("时间", "shíjiān", "время"), ("朋友", "péngyou", "друг")),
         "tj": (("学习", "xuéxí", "омӯхтан"), ("时间", "shíjiān", "вақт"), ("朋友", "péngyou", "дӯст"))}
SCENES = ("writing-notebook", "blank-cards", "lcd-board")
LEFT = "() => !document.querySelector('#shop-scene')"


def advice(scene="writing-notebook", *, lang="uz", source="laklak", practice=True):
    facts = shop_scenes.Facts(char="你", count=4, words=WORDS[lang])
    drawn = shop_scenes.ready(shop_scenes.library()[scene], facts, language=lang)
    offer = SnapshotOffer("p1", source, True, PAGES[source])
    return {"ref": f"{source}:p1", "title": TITLES[lang], "price": "18,50", "photo_url": PHOTO, "link_url": PAGES[source],
            "button": seller_button(offer, lang), "preorder": source == "china_preorder", "practice": practice, "scene": drawn}


class Lesson(Early):
    """The course home; `finish` runs what the page does after a finished lesson."""

    def __init__(self, browser, host, offer, *, broken="", again_at=None, **options):  # noqa: F811
        self.offer, self.broken, self.again_at = offer, broken, again_at
        self.asks, self.views, self.pictures, self.diag = [], [], [], []
        super().__init__(browser, host, None, wait=False, **options)
        self.page.evaluate("""() => { window.went = []; window.next = 0; window.practised = 0;
          if (window.Telegram) Telegram.WebApp.openLink = u => went.push(u); window.open = u => went.push(u);
          App.openMistakes = () => { practised++ }; }""")

    def serve(self, route):
        request, url = route.request, urlsplit(route.request.url)
        path, owner = url.path.replace("/api/v3/pwa/", "/api/v3/"), {"X-HSK-PWA-User-ID": "31"}
        if path == "/api/v3/ad":
            query = parse_qs(url.query)
            self.asks.append((query["placement"][0], query.get("offers"), request.headers.get("x-hsk-time-zone")))
            offer = self.offer if query["placement"] == ["lesson_end"] else None
            route.fulfill(headers=owner, json={"ok": True, "ad": None, "offer": offer, "again_at": None if offer else self.again_at})
        elif path == "/api/v3/ad/view":
            self.views.append({k: v for k, v in request.post_data_json.items() if k != "lang"})
            route.fulfill(headers=owner, json={"ok": True, "view_id": 41})
        elif url.path.startswith("/shop-scenes/") or url.hostname == "shop.example.test":
            self.pictures.append(url.path)
            if self.broken and self.broken in url.path:
                route.fulfill(status=404)
            elif url.hostname == "shop.example.test":
                route.fulfill(content_type="image/svg+xml", body=PICTURE)
            else:
                _, _, rev, name = url.path.split("/")
                route.fulfill(path=str(shop_scenes.picture(rev, name)), content_type="image/webp")
        else:
            super().serve(route)

    def finish(self):
        return self.page.evaluate("() => { window._pendingLessonEndAd = 3; return playLessonEndAd(() => { next++ }); }")

    def opened(self):
        self.finish()
        self.page.locator("#shop-scene").wait_for()
        return self.page

    def after(self, *, action, went=(), practised=0):
        """The screen is gone, the lesson goes on once, and the choice was told with its view."""
        self.page.wait_for_function(LEFT)
        self.page.wait_for_function("() => next === 1")
        self.page.wait_for_timeout(200)
        assert self.page.evaluate("[went, practised, next]") == [list(went), practised, 1]
        shown, left = self.views
        assert (shown["offer"], shown["placement"], shown["lesson_order"], "action" in shown) == (self.offer["ref"], "lesson_end", 3, False)
        assert (left["view_id"], left.get("action"), "offer" in left, left["watched_seconds"] >= 0) == (41, action, False, True)


@pytest.fixture(params=HOSTS)
def lesson(request, browser):  # noqa: F811
    made = []

    def make(offer, **options):
        made.append(Lesson(browser, request.param, offer, **options))
        return made[-1]

    make.host = request.param
    yield make
    for item in made:
        assert item.errors == []
        item.page.close()


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("scene", SCENES)
@pytest.mark.parametrize("width", (320, 390))
def test_the_three_zones_fit_every_phone_in_every_language(lesson, scene, lang, width):
    offer = advice(scene, lang=lang, source="china_preorder" if scene == "blank-cards" else "laklak")
    web = lesson(offer, lang=lang, width=width)
    page = web.opened()
    assert web.asks == [("lesson_end", ["1"], web.asks[0][2])] and web.asks[0][2], "the phone's zone goes with the question"
    assert web.text("#ss-say") == offer["scene"]["say"] and web.text(".ss-go") == offer["button"]
    assert "18,50" in web.text(".ss-row strong") and offer["title"] == web.text(".ss-row b")
    # Nothing is cut, nothing leaves the window, no zone lies on another one.
    layout = page.evaluate("""() => {
      const box = s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom, r.left, r.right]; };
      const cut = [...document.querySelectorAll('#shop-scene h2, #shop-scene p, #shop-scene b, #shop-scene strong, #shop-scene button')]
        .filter(n => n.scrollWidth > n.clientWidth + 1 || n.scrollHeight > n.clientHeight + 2).map(n => n.className || n.tagName);
      return { say: box('#ss-say'), tip: box('.ss-tip'), art: box('.ss-art svg'), goods: box('.ss-goods'), later: box('.ss-later'), cut, w: innerWidth, h: innerHeight };
    }""")
    assert layout["cut"] == []
    assert layout["say"][1] <= layout["tip"][0] and layout["tip"][1] <= layout["art"][0] + 1 and layout["art"][1] <= layout["goods"][0] + 1
    assert layout["later"][1] <= layout["h"] and layout["goods"][2] >= 0 and layout["goods"][3] <= layout["w"]
    assert layout["art"][1] - layout["art"][0] >= 110, "the picture of the process stays readable"
    assert page.locator(".ss-panda svg").count() == 1
    web.shot(f"shop-{scene}")


@pytest.mark.parametrize("source", ("laklak", "china_preorder"))
def test_the_button_opens_the_products_own_seller(lesson, source):
    web = lesson(advice(source=source))
    page = web.opened()
    assert web.text(".ss-go") == {"laklak": "LakLak'da ko'rish", "china_preorder": "Do'konda ko'rish"}[source]
    assert page.locator(".ss-row small").count() == (source == "china_preorder")
    page.locator(".ss-go").click()
    web.after(action="link", went=[PAGES[source]])


def test_free_practice_opens_the_mistakes(lesson):
    web = lesson(advice())
    web.opened().locator(".ss-free").click()
    web.after(action="practice", practised=1)


@pytest.mark.parametrize("practice", (True, False))
def test_later_is_the_one_button_that_closes(lesson, practice):
    """No cross: two buttons for one thing are one too many (owner, 2026-12-28)."""
    web = lesson(advice(practice=practice))
    page = web.opened()
    assert [n.strip() for n in page.locator("#shop-scene button").all_inner_texts()] == [
        "LakLak'da ko'rish", *(["Bepul mashq qilaman"] if practice else []), "Keyinroq"]
    page.locator(".ss-later").click()
    web.after(action=None)


@pytest.mark.parametrize("how", ("NavBack.goBack()", "document.querySelector('#shop-scene').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}))"))
def test_back_and_escape_close_it(lesson, how):
    web = lesson(advice(practice=False))
    web.opened().evaluate(how)
    web.after(action=None)


@pytest.mark.parametrize("broken", ("notebook.webp", "photo.png"))
def test_without_a_picture_nothing_opens_and_the_lesson_goes_on(lesson, broken):
    web = lesson(advice(), broken=broken)
    web.page.evaluate("() => { window.told = []; HskDiag.report = (...a) => told.push(a); }")
    web.finish()
    web.page.wait_for_function("() => next === 1")
    assert web.page.locator("#shop-scene").count() == 0 and web.views == []
    assert web.page.evaluate("told") == [["course_ads", "load_failed", "shop_scene"]]


def test_the_server_is_not_asked_again_before_the_moment_it_named(lesson):
    web = lesson(None, again_at="2999-01-01T00:00:00+00:00")
    for turn in (1, 2):
        web.finish()
        web.page.wait_for_function("n => next === n", arg=turn)
    assert [ask[0] for ask in web.asks].count("lesson_end") == 1
    rest = web.page.evaluate("Number(localStorage.getItem('caa_quiet_lesson_end')) - Date.now()")
    assert 25 * 3600_000 < rest <= 26 * 3600_000, "a wrong clock cannot silence it for weeks"


def test_the_picture_moves_once_and_rests_solved(lesson):
    web = lesson(advice(), motion="no-preference")
    page = web.opened()
    marks = "() => [...document.querySelectorAll('.ss-art g[transform*=scale]')].filter(n => /scale\\((0\\.9|1)/.test(n.getAttribute('transform'))).length"
    begun = page.evaluate(marks)
    page.wait_for_timeout(8000)
    done = page.evaluate(marks)
    assert done > begun, "the solution appears before the learner's eyes"
    still = page.evaluate("() => document.querySelector('.ss-art').innerHTML")
    page.wait_for_timeout(400)
    assert page.evaluate("() => document.querySelector('.ss-art').innerHTML") == still


def test_the_web_moves_as_the_android_app_does(lesson):
    """The numbers of SceneClockTest.kt, by the same scene."""
    web = lesson(advice())
    web.opened()
    got = web.page.evaluate("""() => {
      const word = {kind: 'strokes', id: 'one', box: [100, 100, 1024], steps: [{do: 'write', at: 1, lasts: 2}, {do: 'wipe', at: 5, lasts: 1}]};
      const pen = {kind: 'tool', path: [{to: [0, 0], at: 0}, {follow: 'one'}, {to: [900, 900], at: 7}]};
      const glyph = {strokes: ['M0 0Z', 'M0 0Z'], medians: [[[0, 800], [1000, 800]], [[0, 300], [1000, 300]]]};
      const clock = HskShopScene.clock({layers: [word, pen], glyph}), round = p => p.map(v => Math.round(v));
      return {strokes: [[0, 1], [0, 2], [1, 2], [1, 3]].map(([i, t]) => clock.stroke(word, i, t)),
        pen: [.3, 1, 1.41, 3, 6, 7, 60].map(t => round(clock.tool(pen, t))),
        alpha: [4, 5.5, 6].map(t => clock.alpha(word, t))};
    }""")
    assert got["strokes"] == pytest.approx([0, 1, 0, 1], abs=1e-6)
    assert got["pen"] == [[0, 0], [100, 200], [600, 200], [1100, 700], [1100, 700], [900, 900], [900, 900]]
    assert got["alpha"] == [1, 0.5, 0]
