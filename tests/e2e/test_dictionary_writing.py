"""A word's characters are drawn in the dictionary with the lesson's own card.

The same page serves Telegram and the PWA, alone or inside the course:

- every character of the word is drawn along its strokes, then finished from a
  half when it has four strokes or more;
- the finished word closes the layer and leaves the word open;
- one Back closes the drawing and nothing else;
- nothing is sent to the server.

Chromium or WebKit (PWA_E2E_ENGINE).
"""
import json
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from tests.e2e.test_pwa_installed_trial import browser  # noqa: E402,F401  (fixture)
from tests.e2e.test_pwa_swipe_back import STATE_JS, SWIPE_JS, DictionaryPage  # noqa: E402
from tests.e2e.test_wide_screens_web import static_page  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
COPY = {"uz": ("Yozish", "Tekshirish", "Davom etish", "Tayyor", "To'g'ri!"), "ru": ("Писать", "Проверить", "Продолжить", "Готово", "Верно!"),
        "tj": ("Навиштан", "Санҷидан", "Идома", "Тайёр", "Дуруст!")}


def strokes(char):
    return json.loads((ROOT / f"android/app/src/main/assets/strokes/{ord(char)}.json").read_text(encoding="utf-8"))["medians"]


def opened(browser, word, lang="uz", size=(390, 844), path="/hsk-lugat.html"):
    page = static_page(browser, path, "hsk-lugat.html", size, query=f"lang={lang}&theme=light&embedded=1&char={word}")
    page.locator("#view-detail:not(.hidden) #open-writing").wait_for()
    return page


def draw(page, points, frame=None):
    box = (frame or page).locator(".hw-box svg").bounding_box()
    scale = box["width"] / 1144
    spots = [(box["x"] + (x + 60) * scale, box["y"] + (900 - y + 60) * scale) for x, y in points]
    page.mouse.move(*spots[0])
    page.mouse.down()
    for spot in spots[1:]:
        page.mouse.move(*spot, steps=4)
    page.mouse.up()


@pytest.mark.parametrize("lang", list(COPY))
@pytest.mark.parametrize("path", ["/hsk-lugat.html", "/iphone-pwa/dictionary"])
def test_a_word_is_drawn_character_by_character_and_the_word_stays_open(browser, path, lang):
    write, check, following, done, right = COPY[lang]
    page = opened(browser, "你好", lang, path=path)
    button = page.locator("#open-writing")
    # An icon alone; its name is for the screen reader.
    assert button.get_attribute("aria-label") == write and page.locator("#open-stroke-order").get_attribute("aria-label")
    assert page.locator(".write-ways").evaluate("el => [...el.querySelectorAll('button')].map(b => [...b.childNodes].filter(n => !n.matches?.('.wr-new,svg')).map(n => n.textContent).join('').trim())") == ["", ""]
    page.locator("#open-writing").click()
    page.locator(".write-layer .hw-box").wait_for()
    assert page.locator(".write-layer .fcta").is_disabled() and page.locator(".write-layer .fcta").inner_text().lower() == check.lower()
    deck = [("trace", "你"), ("trace", "好"), ("recall", "你"), ("recall", "好")]
    for index, (mode, char) in enumerate(deck):
        assert page.locator(".hw").get_attribute("data-mode") == mode
        assert page.locator(".hw-box").get_attribute("aria-label") == char
        assert page.locator(".hw-zh").text_content() == "你好"
        assert page.locator(".sh-ttl").inner_text().strip()
        medians = strokes(char)
        for median in medians[len(medians) // 2 if mode == "recall" else 0:]:
            draw(page, median)
        page.locator(".write-layer .fbar.show.ok").wait_for()
        assert page.locator(".write-layer .fmsg").inner_text().strip().endswith(right)
        button = page.locator(".write-layer .fbtn")
        assert button.inner_text().lower() == (done if index == len(deck) - 1 else following).lower()
        button.click()
    page.locator(".write-layer").wait_for(state="detached")
    assert page.locator("#view-detail").is_visible() and page.locator("#detail-hanzi").inner_text() == "你好"
    assert page.evaluate("[document.querySelector('.detail-body').inert, document.documentElement.classList.contains('hsk-shell')]") == [False, False]
    assert page.failures == []


def test_one_back_closes_the_drawing_and_the_next_one_the_word(browser):
    page = opened(browser, "学习")
    page.locator("#open-writing").click()
    page.locator(".hw-box").wait_for()
    page.evaluate("HSKResourceBack()")
    assert page.locator(".write-layer").count() == 0 and page.locator("#view-detail").is_visible()
    page.locator("#open-writing").click()
    page.locator(".wr-x").click()
    assert page.locator(".write-layer").count() == 0 and page.locator("#view-detail").is_visible()
    page.evaluate("HSKResourceBack()")
    assert page.locator("#view-list").is_visible() and not page.locator("#view-detail").is_visible()
    assert page.failures == []


def test_a_character_without_strokes_is_left_out_and_a_word_without_any_says_so(browser):
    page = opened(browser, "你好")
    page.wait_for_function("window.HSK_EXTRA_DONE")
    page.evaluate("delete STROKES['你']")
    page.locator("#open-writing").click()
    page.locator(".hw-box").wait_for()
    assert page.locator(".hw-box").get_attribute("aria-label") == "好"
    page.locator(".wr-x").click()
    page.evaluate("delete STROKES['好']")
    page.locator("#open-writing").click()
    page.locator(".wr-fail").wait_for()
    assert page.locator(".wr-fail").inner_text().strip()
    page.locator(".wr-x").click()
    assert page.locator(".write-layer").count() == 0


def test_skipping_goes_on_and_the_new_label_is_told_twice(browser):
    page = opened(browser, "人")
    page.locator(".wr-new.on").wait_for()
    assert page.locator(".wr-new").inner_text() == "Yangi"
    page.locator(".wr-new").wait_for(state="detached")
    assert page.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith('hsk_new_label_v1:')))).dictionary_writing") == 1
    page.locator("#open-writing").click()
    page.locator(".hw-skip").click()
    # Two strokes are no half to finish: one card, and its skip ends the deck.
    page.locator(".write-layer").wait_for(state="detached")
    assert page.locator("#view-detail").is_visible()


@pytest.mark.parametrize("size", [(320, 568), (375, 667), (390, 844), (430, 932), (932, 430), (1440, 900)])
def test_the_square_and_the_button_are_in_sight(browser, size):
    page = opened(browser, "谢谢", "ru", size)
    page.locator("#open-writing").click()
    page.locator(".hw-box").wait_for()
    square, button, layer = (page.locator(f".write-layer {name}".replace(".write-layer self", ".write-layer")).bounding_box() for name in (".hw-box", ".fcta", "self"))
    assert square["width"] >= 200 and square["x"] >= layer["x"] and square["x"] + square["width"] <= layer["x"] + layer["width"]
    assert button["y"] + button["height"] <= layer["y"] + layer["height"]
    if size[1] > 500:
        assert square["y"] + square["height"] <= button["y"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_a_swipe_back_in_the_course_closes_only_the_drawing(browser):
    page = DictionaryPage("uz").open(browser, 390)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.locator('#nav [data-s="mashq"]').click()
    page.evaluate("RESOURCE.open('dict')")
    frame = page.frame_locator("#resource-dict iframe")
    frame.locator("#list .row").first.click()
    frame.locator("#open-writing").click()
    frame.locator(".hw-box").wait_for()
    # A finger on the square draws: the course page behind must not take it as a swipe.
    first = strokes(frame.locator(".hw-box").get_attribute("aria-label"))[0]
    before = int(frame.locator(".hw-box").get_attribute("data-left"))
    draw(page, first, frame)
    assert int(frame.locator(".hw-box").get_attribute("data-left")) == before - 1
    page.add_script_tag(content=SWIPE_JS)
    page.evaluate("__swipe(8, 330)")
    frame.locator(".write-layer").wait_for(state="detached")
    state = page.evaluate(STATE_JS)
    assert state == {"dictionaryOpen": True, "detailOpen": True, "listOpen": False, "screen": "mashq"}
    assert errors == []
