"""The ad in the centre of the screen comes after our own windows, on both learner web hosts.

The real page with a mocked server (openspec/changes/one-ad-order). No account
data, no production request.
"""
from urllib.parse import urlsplit

import pytest

from tests.e2e.test_course_quests_web import PATHS, STATIC, browser  # noqa: F401
from tests.e2e.test_early_days_web import GOAL, HOSTS, Early

AD = {"id": 1, "title": "Ad", "media_type": "photo", "media_url": "/ad.svg", "ad_type": "odiy",
      "link_url": None, "duration_seconds": 7, "skip_after_seconds": 0, "placement": "screen_center"}
PICTURE = '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920"><rect width="1080" height="1920" fill="#B23530"/></svg>'
SHOWN = ".caa-app.on"
# Asks for the held ad script only after the page has had its map for a while.
RELEASE = """<script>const wait = setInterval(() => { if (typeof MAP === 'undefined' || !MAP || !MAP.units) return;
  clearInterval(wait); setTimeout(() => fetch('/release'), 900); }, 50);</script>"""


class Centre(Early):
    """The course home with one ad for its centre; `late` lets the ad script in after the page has opened."""

    def __init__(self, browser, host, moment, *, setup=False, late=False, ad=None, width=390):  # noqa: F811
        self.setup, self.late, self.held, self.asked, self.viewed, self.watched = setup, late, None, 0, 0, None
        self.creative = {**AD, **(ad or {})}
        super().__init__(browser, host, moment, wait=False, width=width)

    def map(self):
        payload = super().map()
        if self.setup:
            payload["study_setup"] = {"pending": True, "daily_minutes": 10, "daily_goal_xp": 40,
                                      "preferred_focus": None, "goal_chosen": False}
        return payload

    def serve(self, route):
        path = urlsplit(route.request.url).path.replace("/api/v3/pwa/", "/api/v3/")
        if path == "/api/v3/ad":
            self.asked += 1
            route.fulfill(json={"ok": True, "ad": self.creative, "placement": "screen_center"}, headers={"X-HSK-PWA-User-ID": "31"})
        elif path == "/ad.svg":
            route.fulfill(content_type="image/svg+xml", body=PICTURE)
        elif path == "/api/v3/ad/view":
            self.viewed, self.watched = self.viewed + 1, route.request.post_data_json["watched_seconds"]
            route.fulfill(json={"ok": True}, headers={"X-HSK-PWA-User-ID": "31"})
        elif self.late and path == PATHS["telegram"]:
            route.fulfill(content_type="text/html", body=(STATIC / "course-v3.html").read_text(encoding="utf-8").replace(
                "<head>", "<head>" + RELEASE, 1))
        elif self.late and path.endswith("/course_v3_data/ads.js"):
            self.held = route
        elif path == "/release":
            route.fulfill(body="")
            self.held.fulfill(path=str(STATIC / "course_v3_data/ads.js"), content_type="application/javascript")
        else:
            super().serve(route)

    def ad(self):
        return self.page.locator(SHOWN)


@pytest.fixture(params=HOSTS)
def centre(request, browser):  # noqa: F811
    made = []

    def make(moment, **options):
        made.append(Centre(browser, request.param, moment, **options))
        return made[-1]

    make.host = request.param
    yield make
    for item in made:
        assert item.errors == []
        item.page.close()


def test_an_ordinary_opening_shows_the_ad_once_and_counts_it(centre):
    web = centre(None)
    web.ad().wait_for()
    web.page.locator(".caa-app-x").click()
    web.page.wait_for_function("s => !document.querySelector(s)", arg=SHOWN)
    web.page.evaluate("() => { MAP = {...MAP}; renderAll(); }")
    web.page.wait_for_timeout(2200)
    assert (web.ad().count(), web.asked, web.viewed) == (0, 1, 1)


@pytest.mark.parametrize("width", (320, 390))
def test_the_picture_fills_the_window_and_only_a_set_link_has_a_button(centre, width):
    web = centre(None, ad={"link_url": "https://example.com/a", "button_text": "Ochish", "skip_after_seconds": 2}, width=width)
    web.ad().wait_for()
    page, ring, link = web.page, web.page.locator(".caa-app-x"), web.page.locator(".caa-app-cta")
    assert ring.is_disabled() and link.inner_text() == "Ochish" and page.locator(".caa-app-sound").is_hidden()
    # Shown whole, whatever its shape: never cropped to fill the screen.
    assert page.evaluate("() => [...document.querySelectorAll('.caa-app img, .caa-app video')].map(n => getComputedStyle(n).objectFit)") == ["contain"] * 2
    box = page.locator(".caa-app img").bounding_box()
    assert (box["width"], box["height"]) == (width, page.viewport_size["height"])
    page.evaluate("() => { window.went = []; if (window.Telegram) Telegram.WebApp.openLink = u => went.push(u); window.open = u => went.push(u); }")
    link.click()
    assert page.evaluate("went") == ["https://example.com/a"] and web.ad().count() == 1
    page.wait_for_function("() => !document.querySelector('.caa-app-x').disabled")
    ring.click()
    page.wait_for_function("s => !document.querySelector(s)", arg=SHOWN)
    assert web.watched >= 2


def test_the_longest_words_from_the_admin_fit_the_button(centre):
    words = "Записаться на бесплатный пробный урок китайского языка с учителем"[:64]
    web = centre(None, ad={"link_url": "https://example.com/a", "button_text": words}, width=320)
    web.ad().wait_for()
    link = web.page.locator(".caa-app-cta")
    assert link.inner_text() == words
    assert link.evaluate("n => n.scrollWidth <= n.clientWidth && n.scrollHeight <= n.clientHeight")
    box = link.bounding_box()
    assert box["x"] >= 16 and box["x"] + box["width"] <= 304 and box["y"] + box["height"] <= web.page.viewport_size["height"] - 16


def test_words_without_a_link_make_no_button(centre):
    web = centre(None, ad={"button_text": "Ochish"})
    web.ad().wait_for()
    assert web.page.locator(".caa-app-foot button:visible").count() == 0


def test_without_a_link_there_is_no_button(centre):
    web = centre(None)
    web.ad().wait_for()
    assert web.page.locator(".caa-app-foot button:visible").count() == 0


def test_a_picture_that_does_not_load_is_left_out(centre):
    web = centre(None, ad={"media_url": "/no-such-picture.png"})
    web.page.wait_for_timeout(2500)
    assert (web.asked, web.ad().count(), web.viewed) == (1, 0, 0)


def test_the_goal_for_the_year_comes_first_and_the_ad_waits_for_it(centre):
    web = centre(GOAL)
    web.page.locator("#sheet.on .hm-ask").wait_for()
    web.page.wait_for_timeout(1500)
    assert (web.ad().count(), web.asked) == (0, 0)
    web.page.locator(".hm-later").click()
    web.ad().wait_for()
    assert web.page.locator("#sheet.on").count() == 0


def test_a_celebration_comes_first(centre):
    web = centre({"kind": "goal_reached", "key": "goal-reached:2026-12-28:7", "streak": 7})
    web.page.locator("#levelup.on.mo-mode").wait_for()
    web.page.wait_for_timeout(1500)
    assert (web.ad().count(), web.asked) == (0, 0)


def test_the_study_question_never_opens_over_the_ad(centre):
    """It opens by itself in the Mini App alone; the PWA asks it elsewhere."""
    web = centre(None, setup=True)
    if web.host == "pwa":
        web.ad().wait_for()
        return
    web.page.locator("#sheet.on").wait_for()
    web.page.wait_for_timeout(1500)
    assert (web.ad().count(), web.asked) == (0, 0)
    web.page.evaluate("NavBack.goBack()")
    web.ad().wait_for()


@pytest.mark.parametrize("centre", ["telegram"], indirect=True)
def test_a_map_that_comes_before_the_ad_script_does_not_lose_the_ad(centre):
    web = centre(None, late=True)
    web.ad().wait_for()
    assert web.asked == 1
