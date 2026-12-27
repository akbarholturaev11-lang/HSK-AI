"""Record the clips and stills of hskai.app from the real learner pages.

    python scripts/record_public_site_media.py uz ru tj --out /tmp/site-media --film film.webm

The pages are the ones the PWA serves, with every section of the code open and a mocked server: no account,
no production request; names, points and answers are samples. Every notable section gets a clip that shows it at
work and a still for a visitor without motion: all of them on the features page, three on the home page. Look at every still and clip, then copy `product-*`
to app/static/assets/site-preview and raise MEDIA_VERSION in app/public_site/render.py.

`--film` is what plays in Lenta: the project's own drawing, never a film of somebody else on a public page.
Build docs/learning-retention/story-series/demo as its README says, then
ffmpeg -framerate 30 -i fr/%04d.jpg -vf crop=720:608:0:330 -c:v libvpx -b:v 4M film.webm

HERO is the clip of the first view, cut from the others. Its seconds are a contract with
app/static/public-site-media.js, which changes the Panda and the colour behind it.

Needs the packages of requirements-dev.txt, a Chromium for Playwright and ffmpeg with libx264 and libwebp.
"""
import argparse
import base64
import io
import json
import re
import subprocess
import sys
import threading
import time
import wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from app.services.course_hsk_exam_service import CourseHskExamService  # noqa: E402
from app.services.course_v3_vocab import words_for_level  # noqa: E402
from tests.e2e import test_card_shell as shell  # noqa: E402
from tests.e2e import test_course_friends_web as friends  # noqa: E402
from tests.e2e import test_course_quests_web as quests  # noqa: E402
from tests.e2e import test_pwa_practice_entry as practice  # noqa: E402
from tests.e2e import test_ready_phrases as phrases_page  # noqa: E402
from tests.e2e import test_writing_card as writing_card  # noqa: E402
from tests.e2e.test_iphone_pwa_voice_v8 import voice_document  # noqa: E402
from tests.e2e.test_pwa_session_back import LessonPage  # noqa: E402
from tests.e2e.test_stories_web import FIRE, Lenta  # noqa: E402
from tests.e2e.test_training_hub_web import Course  # noqa: E402

WIDTH, HEIGHT = 390, 844
STATIC = quests.STATIC
STROKES = ROOT / "android/app/src/main/assets/strokes"
SITE_LANG = {"uz": "uz", "ru": "ru", "tj": "tg"}
SCREEN = {"viewport": {"width": WIDTH, "height": HEIGHT}, "is_mobile": True, "has_touch": True}
PLAN = (("continue_lesson", None, False), ("skill_drill", "characters", False), ("voice_dialog", None, False),
        ("mistake_review", None, False))
TRAINING = {"recognition": 12, "pronunciation": 6, "mistakes": 4, "stories": 1}
#: (slot, from, seconds): the first view. The scenes of app/static/public-site-media.js start at the same seconds.
#: The owner (2026-12-27): Lenta, a character drawn to its last stroke and the order of the strokes are all in it.
HERO = (("path", 0, 4), ("lesson", 1, 4.5), ("writing", .3, 5), ("lenta", .4, 5.5), ("dictionary", .4, 8.6),
        ("lesson", 7, 3.2), ("training", .5, 3.5), ("test", .6, 3.5), ("ai", .4, 4.6), ("tasks", .4, 4), ("rating", .6, 3))
WATER = {"uz": "suv", "ru": "вода", "tj": "shui"}
#: Words of HSK 1 in the list of mistakes: the word, what the learner took it for, how many times it was right since.
MISSED = (("来", "去", 2), ("老师", "学生", 1), ("明天", "昨天", 1), ("水果", "苹果", 0))
#: Real answers of the product's own AI (greeting, question, answer), kept from the recording of December 2026.
AI = {
    "uz": (("嗨，是我。我们随便聊聊吧，别紧张。", "Hāi, shì wǒ. Wǒmen suíbiàn liáo liao ba, bié jǐnzhāng.",
            "Salom, bu men. Keling, erkin suhbatlashamiz, xavotir olmang."),
           "“你好”是什么意思？",
           ("你好是“salom”的意思。你今天好吗？", "Nǐ hǎo shì “salom” de yìsi. Nǐ jīntiān hǎo ma?",
            "\"Nihao\" \"salom\" degan ma'noni anglatadi. Bugun ahvolingiz yaxshimi?")),
    "ru": (("你好呀，今天心情怎么样？", "Nǐ hǎo ya, jīntiān xīnqíng zěnme yàng?", "Привет, как настроение сегодня?"),
           "“你好”是什么意思？",
           ("你好是“hello”。你今天好吗？", "Nǐ hǎo shì “hello”. Nǐ jīntiān hǎo ma?",
            "«Нихао» означает «привет». Как твои дела сегодня?")),
    "tj": (("哎，找到你啦！今天想聊点什么呢？", "Āi, zhǎodào nǐ la! Jīntiān xiǎng liáo diǎn shénme ne?",
            "Ҳа, шуморо ёфтам! Имрӯз дар бораи чӣ гап занем?"),
           "«你好» чӣ маъно дорад? Ба тоҷикӣ бо ҳарфҳои кириллӣ фаҳмонед.",
           ("“你好”是“салом”的意思。", "“Nǐ hǎo” shì “salom” de yìsi.", "«Нихао» маънояш «салом» аст.")),
}
SCROLL = """to => { const from = scrollY, start = performance.now(); (function go(now) {
  const k = Math.min(1, (now - start) / 1900), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
  scrollTo({top: from + to * e, behavior: 'instant'}); if (k < 1) requestAnimationFrame(go) })(start) }"""
#: Where the finger is: a visitor sees what was pressed. It belongs to the recording, not to the product.
FINGER = """([x, y]) => { const dot = document.createElement('div'); dot.popover = 'manual';
  dot.style.cssText = `position:fixed;inset:auto;left:${x - 22}px;top:${y - 22}px;width:44px;height:44px;margin:0;padding:0;border:2px solid #fffc;
    border-radius:50%;background:#1d1b1766;box-shadow:0 2px 10px #0003;pointer-events:none;overflow:visible`;
  document.documentElement.append(dot); dot.showPopover();
  dot.animate([{opacity: 0, transform: 'scale(1.5)'}, {opacity: 1, transform: 'scale(1)', offset: .4}, {opacity: 1, offset: .6},
    {opacity: 0, transform: 'scale(.8)'}], {duration: 620, easing: 'ease-out'}).onfinish = () => dot.remove() }"""


def said(row):
    return {"chinese_reply": row[0], "pinyin": row[1], "translation": row[2]}


def tap(page, locator):
    locator.scroll_into_view_if_needed()
    box = locator.bounding_box()
    page.evaluate(FINGER, [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
    page.wait_for_timeout(260)
    locator.click()


class LearnerDay(Course):
    """The HSK 1 course with every section of the code open: a first day, or a day with the plan done."""

    def __init__(self, *args, first=True, **kwargs):
        self.first = first
        super().__init__(*args, level="hsk1", motion="no-preference", training=TRAINING, **kwargs)

    def map(self):
        if self.first:
            self.xp = 0
        payload = super().map()
        course = json.loads((STATIC / "course_v3_data/hsk1.json").read_text(encoding="utf-8"))
        payload.update(units=course["units"], card_shell=2, quests=self.quests(), foundation={
            "id": "starter0_hsk1", "version": 1, "required": False, "completed": False, "status": "optional"})
        payload["user"]["name"] = "HSK AI"
        payload["progress"]["completed"] = 0
        payload["today"]["tasks"][0]["ref"] = "hsk1:1"
        if self.first:
            payload["progress"].update(xp=0, streak=0, daily_xp=0)
            payload["today"].update(streak=0, done_xp=0)
        return payload


class Rating(friends.Web):
    """The rating with sample names, and nobody's own among them."""

    def map(self):
        payload = super().map()
        payload["user"]["name"] = "Aziza"
        return {**payload, "training": TRAINING, "card_shell": 2}

    def rows(self):
        return [{**row, "name": "Aziza"} if row["is_current_user"] else row for row in super().rows()]


class Practice(shell.PwaHost):
    """The practice pages: a real exam of HSK 1 and a review of a few of its words."""

    def __init__(self, lang):
        super().__init__(lang, True)
        self.words = {row["zh"]: {"pinyin": row["pinyin"], **row["meaning"]} for row in words_for_level("hsk1")}

    def answer(self, path, route):
        lang = self.lang
        if path == practice.LIST:
            route.fulfill(json={"ok": True, "targets": [{
                "id": at, "kind": "word", "category": "word", "zh": zh, "pinyin": self.words[zh]["pinyin"], "meaning": self.words[zh][lang],
                "wrong": self.words[other][lang], "sources": ["test" if at % 2 else "lesson"], "passed": passed, "required": 3}
                for at, (zh, other, passed) in enumerate(MISSED)],
                "summary": {"total": len(MISSED), "categories": {"word": len(MISSED)}}, "pagination": {"has_more": False}})
        elif path == practice.REVIEW:
            prompt = {"uz": "Ma'nosini tanlang", "ru": "Выберите значение", "tj": "Маъноро интихоб кунед"}[lang]
            route.fulfill(json={"ok": True, "session": {"id": "recording", "questions": [
                {"id": f"r{at}", "format": "meaning_choice", "category": "word", "prompt": prompt, "sentence": zh,
                 "options": [self.words[other][lang], self.words[zh][lang], *(self.words[one][lang] for one in ("书", "茶"))]}
                for at, (zh, other, _) in enumerate(MISSED)]}})
        elif path == "/api/v3/pwa/mistakes/review/answer":
            chosen = route.request.post_data_json["selected_index"]
            route.fulfill(json={"ok": True, "selected_index": chosen, "correct_index": 1, "correct": chosen == 1,
                                "correct_answer": self.words[MISSED[0][0]][lang]})
        elif path == practice.EXAM:
            route.fulfill(json={"ok": True, "session": {**CourseHskExamService.load_material("hsk1", lang), "id": "recording"}})
        elif path == "/api/v3/tts":
            route.fulfill(content_type="audio/wav", body=silence(1))
        else:
            super().answer(path, route)

    def section(self, browser, kind):
        page = self.start(browser, WIDTH, HEIGHT)
        page.set_default_timeout(8000)
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_function("window.shellOn && shellOn()")
        page.route("**/api/v3/pwa/feedback/**", lambda route: route.fulfill(json={"ok": False}))
        page.evaluate("k => RESOURCE.openPractice('/course_v3_' + k + '.html?lang=' + LANG + '&level=hsk1')", kind)
        frame = practice.child(page, kind)
        frame.wait_for_function(practice.READY[kind])
        page.wait_for_timeout(900)
        return page, frame


class OwnFilm(Lenta):
    """Lenta with the film of `--film`; its poster is a frame of the same film."""

    def __init__(self, browser, film, poster, lang):
        self.film, self.still = film.read_bytes(), poster.read_bytes()
        super().__init__(browser, "pwa", lang=lang, motion="no-preference", parts=((FIRE, 3),), new=(), due=(), stories=1)

    def media(self, route, path, whole=False):
        if path.endswith(".webp"):
            return route.fulfill(content_type="image/webp", body=self.still)
        asked = route.request.headers.get("range")
        start, _, end = (asked or "bytes=0-")[6:].partition("-")
        start, end = int(start), min(int(end or len(self.film)), len(self.film) - 1)
        route.fulfill(status=206 if asked else 200, body=self.film[start:end + 1], headers={
            "Content-Type": "video/webm", "Accept-Ranges": "bytes", "Access-Control-Allow-Origin": "*",
            **({"Content-Range": f"bytes {start}-{end}/{len(self.film)}"} if asked else {})})


def run(folder, *command):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, command)], cwd=folder, check=True)


def silence(seconds):
    data = io.BytesIO()
    with wave.open(data, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(16000)
        sound.writeframes(b"\0\0" * int(16000 * seconds))
    return data.getvalue()


class Recorder:
    def __init__(self, folder):
        self.folder, self.clips = folder, {}

    def still(self, page, slot):
        page.screenshot(path=str(self.folder / f"{slot}.png"))

    def clip(self, page, slot, seconds, act=None):
        """Every frame the page draws, each with its own time. ``act`` begins with the clip and keeps its own pauses."""
        name = f"{slot}-{len(self.clips.setdefault(slot, []))}"
        session, frames = page.context.new_cdp_session(page), []

        def got(event):
            frames.append((event["metadata"]["timestamp"], base64.b64decode(event["data"])))
            session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
        session.on("Page.screencastFrame", got)
        first = page.screenshot(type="jpeg", quality=96)
        session.send("Page.startScreencast", {"format": "jpeg", "quality": 96, "everyNthFrame": 1})
        began = time.time()
        if act:
            act()
        late = time.time() - began - seconds
        assert late < 0, f"{name} needs {late:.1f} s more"
        page.wait_for_timeout(-late * 1000)
        session.send("Page.stopScreencast")
        session.detach()
        frames = [(began, first)] + [frame for frame in frames if began < frame[0] < began + seconds]
        lines = []
        for index, (shown, data) in enumerate(frames):
            (self.folder / f"{name}-{index:04d}.jpg").write_bytes(data)
            until = frames[index + 1][0] if index + 1 < len(frames) else began + seconds
            lines += [f"file '{name}-{index:04d}.jpg'", f"duration {max(until - shown, .001):.4f}"]
        lines.append(f"file '{name}-{len(frames) - 1:04d}.jpg'")
        (self.folder / f"{name}.txt").write_text("\n".join(lines), encoding="utf-8")
        run(self.folder, "-f", "concat", "-safe", "0", "-i", f"{name}.txt", "-vf",
            f"fps=25,scale={WIDTH}:{HEIGHT},format=yuv420p,trim=duration={seconds}", "-c:v", "libx264", "-qp", "4", "-an",
            f"{name}.mp4")
        self.clips[slot].append(name)

    def joined(self, names, target, *how):
        (self.folder / f"list-{target}.txt").write_text("\n".join(f"file '{name}.mp4'" for name in names), encoding="utf-8")
        run(self.folder, "-f", "concat", "-safe", "0", "-i", f"list-{target}.txt", "-c:v", "libx264", *how, "-pix_fmt", "yuv420p",
            "-an", "-map_metadata", "-1", f"{target}.mp4")

    def finish(self, lang):
        for_web = ("-preset", "slow", "-crf", "25", "-movflags", "+faststart")
        for slot, names in self.clips.items():
            self.joined(names, f"{slot}-all", "-qp", "4")
            self.joined([f"{slot}-all"], f"product-{lang}-{slot}", *for_web)
        self.hero(lang, for_web)
        for name in ("hero", *self.clips):
            run(self.folder, "-i", f"{name}.png", "-c:v", "libwebp", "-quality", "86", "-map_metadata", "-1",
                f"product-{lang}-{name}.webp")

    def hero(self, lang, for_web):
        for at, (slot, start, seconds) in enumerate(HERO):
            run(self.folder, "-i", f"{slot}-all.mp4", "-vf", f"trim=start={start}:duration={seconds},setpts=PTS-STARTPTS",
                "-c:v", "libx264", "-qp", "4", "-an", f"hero-{at}.mp4")
        self.joined([f"hero-{at}" for at in range(len(HERO))], f"product-{lang}-hero", *for_web)


def course(browser, take, lang):
    it = LearnerDay(browser, "pwa", lang=lang, plan=PLAN, chest=None, opened=0)
    page = it.page
    page.wait_for_timeout(1500)
    take.still(page, "path")

    def down_and_up():
        page.wait_for_timeout(1650)
        page.evaluate(SCROLL, 620)
        page.wait_for_timeout(3100)
        page.evaluate(SCROLL, -620)
    take.clip(page, "path", 7.4, down_and_up)
    it.hub()
    page.wait_for_timeout(700)
    take.still(page, "training")

    def choose():
        page.wait_for_timeout(1500)
        box = page.locator("#m-recog").bounding_box()
        page.evaluate(FINGER, [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
    take.clip(page, "training", 2, choose)
    it.close()


def recognition(browser, take, lang):
    page, frame = Practice(lang).section(browser, "recognition")

    def two_answers():
        for number in (1, 2):
            page.wait_for_timeout(900)
            tap(page, frame.locator(".tile").nth(frame.evaluate("quiz[qi].opts.findIndex(one => one.h === quiz[qi].zh)")))
            if number == 1:
                frame.wait_for_function("qi === 1 && !answered")
    take.clip(page, "training", 5.8, two_answers)
    page.close()


def exam(browser, take, lang):
    page, frame = Practice(lang).section(browser, "test")
    take.still(page, "test")

    def three_answers():
        page.wait_for_timeout(900)
        tap(page, frame.locator("#ex-list [onclick^='openExam(']").first)
        for right in (0, 1, 0):
            at = frame.evaluate("ei") if right or frame.locator("#exam.on").count() else 0
            frame.wait_for_selector("#exam.on .opt")
            page.wait_for_timeout(1000)
            tap(page, frame.locator("#exam .opt").nth(right))
            frame.wait_for_function("at => ei > at", arg=at)
    take.clip(page, "test", 8.4, three_answers)
    page.close()


def mistakes(browser, take, lang):
    page, frame = Practice(lang).section(browser, "mistakes")
    take.still(page, "mistakes")

    def one_answer():
        page.wait_for_timeout(1300)
        tap(page, frame.locator("#content button[onclick='startReview()']"))
        frame.wait_for_selector("#review:not([hidden]) .rv-opt")
        page.wait_for_timeout(1200)
        tap(page, frame.locator(".rv-opt").nth(1))
    take.clip(page, "mistakes", 5.6, one_answer)
    page.close()


def lesson(browser, take, lang):
    fixture = LessonPage(lang=lang)
    fixture.data["card_shell"] = 2
    page = fixture.open(browser)
    page.set_default_timeout(8000)
    page.emulate_media(reduced_motion="no-preference")
    page.wait_for_function("window.shellOn && shellOn()")
    page.evaluate("startLesson(0)")
    page.wait_for_function("document.querySelector('#flow.on') && Flow.queue.length > 3")
    page.wait_for_timeout(1100)
    take.still(page, "hero")
    take.clip(page, "lesson", 3.5)
    page.evaluate("Flow.i = 1; renderFlowCard()")
    page.wait_for_timeout(500)
    take.clip(page, "lesson", 2.5)
    take.still(page, "lesson")
    after, dialogue = shell.cards("meaning_guess", 1)[0], shell.cards("dialog_cloze", 3)[0]
    page.evaluate(shell.START, [dialogue, after, after])
    page.wait_for_timeout(600)

    def answer():
        page.wait_for_timeout(1500)
        tap(page, page.locator("#flow .opt", has_text=re.compile(re.escape(dialogue["options"][dialogue["correct_index"]]) + "$")).first)
        page.wait_for_timeout(500)
        if page.locator("#f-cta").is_enabled() and not page.locator("#f-bar.show").count():
            tap(page, page.locator("#f-cta"))
    take.clip(page, "lesson", 5, answer)
    page.close()


def writing(browser, take, lang):
    data, (card,) = writing_card.with_mode("trace")
    _, page = shell.opened(browser, "pwa", lang)
    page.emulate_media(reduced_motion="no-preference")
    page.evaluate(writing_card.START, [data, None, True])
    page.wait_for_timeout(700)

    def finger(points):
        """One stroke at the speed of a hand."""
        box = page.locator(".hw-box svg").bounding_box()
        scale = box["width"] / 1144
        spots = [(box["x"] + (x + 60) * scale, box["y"] + (900 - y + 60) * scale) for x, y in points]
        page.mouse.move(*spots[0])
        page.mouse.down()
        for (x0, y0), (x1, y1) in zip(spots, spots[1:]):
            steps = max(1, round(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 / 14))
            for step in range(1, steps + 1):
                page.mouse.move(x0 + (x1 - x0) * step / steps, y0 + (y1 - y0) * step / steps)
                page.wait_for_timeout(12)
        page.mouse.up()

    def write():
        page.wait_for_timeout(700)
        for at, median in enumerate(card["medians"]):
            finger(median)
            page.wait_for_timeout(230)
            if at == len(card["medians"]) - 3:
                take.still(page, "writing")
        page.wait_for_selector("#f-bar.show.ok")
    take.clip(page, "writing", 6.6, write)
    page.close()


def lenta(browser, take, lang, film):
    poster = take.folder / "poster.webp"
    run(take.folder, "-ss", "10", "-i", film, "-frames:v", "1", poster.name)
    it = OwnFilm(browser, film, poster, lang)
    page = it.enter()
    it.playing()
    it.to(8.2)
    page.wait_for_timeout(300)

    def word():
        it.wait("document.querySelector('.le-ln.on').dataset.line === '3'")
        page.wait_for_timeout(1300)
        take.still(page, "lenta")
        tap(page, page.locator(".le-ln.on [data-word='担心']"))
        page.locator(".le-word.on").wait_for()
    take.clip(page, "lenta", 7.6, word)
    it.close()


def dictionary(browser, take, lang):
    context = browser.new_context(**SCREEN)
    page = context.new_page()
    page.set_default_timeout(8000)

    def serve(route):
        url = urlsplit(route.request.url)
        if url.path == "/iphone-pwa/dictionary":
            route.fulfill(content_type="text/html", path=str(STATIC / "hsk-lugat.html"))
        elif url.path == "/api/v3/stroke":
            route.fulfill(content_type="application/json", path=str(STROKES / (parse_qs(url.query)["char"][0] + ".json")))
        else:
            phrases_page._serve_static(route)
    page.route("**/*", serve)
    page.goto(f"{phrases_page.BASE_URL}/iphone-pwa/dictionary?lang={lang}")
    page.locator("#list .row").first.wait_for()
    page.wait_for_timeout(500)
    take.still(page, "dictionary")

    def find():
        page.wait_for_timeout(600)
        tap(page, page.locator("#search"))
        page.locator("#search").press_sequentially(WATER[lang], delay=140)
        page.wait_for_timeout(600)
        tap(page, page.locator("#list .row", has=page.locator(".h", has_text=re.compile("^水$"))))
        page.wait_for_timeout(900)
        tap(page, page.locator("#open-stroke-order"))
        page.wait_for_timeout(700)
        tap(page, page.locator("#ctrl-playpause"))
    take.clip(page, "dictionary", 9.6, find)
    context.close()


def phrases(browser, take, lang):
    context = browser.new_context(**SCREEN)
    page = context.new_page()
    page.set_default_timeout(8000)
    page.route(phrases_page.BASE_URL + "/**", phrases_page._serve_static)
    page.goto(f"{phrases_page.BASE_URL}/iphone-pwa/phrases?lang={lang}")
    page.locator(".phrase-play").first.wait_for()
    page.wait_for_timeout(500)

    def choose():
        page.wait_for_timeout(900)
        tap(page, page.locator(".chip").nth(6))
        page.wait_for_timeout(1000)
        tap(page, page.locator(".phrase-toggle").nth(0))
        page.wait_for_timeout(1200)
        tap(page, page.locator(".phrase .save").nth(0))
        page.wait_for_timeout(500)
        take.still(page, "phrases")
    take.clip(page, "phrases", 6.4, choose)
    context.close()


def tasks(browser, take, lang):
    it = LearnerDay(browser, "pwa", lang=lang, first=False, plan=tuple((kind, skill, True) for kind, skill, _ in PLAN))
    page = it.page
    page.wait_for_timeout(1200)

    def chest():
        page.wait_for_timeout(700)
        tap(page, page.locator(".tplan .tgo"))
        page.locator("#qs-over .qs-btn").wait_for()
        page.wait_for_timeout(1500)
        tap(page, page.locator("#qs-over .qs-btn"))
        page.wait_for_timeout(1300)
        tap(page, page.locator(".qst"))
        page.locator("#quests .qs-week").wait_for()
        page.wait_for_timeout(900)
        take.still(page, "tasks")
    take.clip(page, "tasks", 9, chest)
    it.close()


def rating(playwright, take, lang):
    it = Rating(playwright, "pwa", lang=lang)
    page = it.page
    page.emulate_media(reduced_motion="no-preference")
    it.open_rating()
    page.wait_for_timeout(700)
    take.still(page, "rating")

    def person():
        page.wait_for_timeout(1200)
        tap(page, page.locator("#s-rating button.lr").nth(1))
        page.locator("#upov.on #upov-friend > *:not(.fr-sk)").first.wait_for()
        page.wait_for_timeout(1700)
        it.back()
        page.wait_for_timeout(500)
        it.open_friends()
    take.clip(page, "rating", 6.4, person)
    assert it.errors == [], it.errors
    it.browser.close()


def voice(browser, take, lang):
    greeting, question, answer = AI[lang]

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(STATIC)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(**SCREEN)
    context.add_init_script(
        "localStorage.setItem('hsk_voice_pinyin','1');localStorage.setItem('hsk_voice_translation','1')")
    page, errors = context.new_page(), []
    page.set_default_timeout(8000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    replies = {
        "/api/v3/pwa-auth/session": {"user_id": 5, "csrf": "recording", "language": lang},
        "/api/v3/pwa/voice/me": {"remaining_voice_limit": 3, "language": lang},
        "/api/v3/pwa/voice/session/start": {"session_id": "recording", "live_available": False,
                                            "opening_message": said(greeting)},
        "/api/v3/pwa/voice/message": {"transcription": question, **said(answer), "remaining_limit": 2, "turn_count": 1,
                                      "session_should_end": False},
    }

    def api(route):
        path = urlsplit(route.request.url).path
        if path == "/iphone-pwa/practice/voice":
            route.fulfill(content_type="text/html", body=voice_document())
        elif path == "/api/v3/tts":
            route.fulfill(content_type="audio/wav", body=silence(8))
        else:
            route.fulfill(json={"ok": True, **replies.get(path, {})}, headers={"X-HSK-PWA-User-ID": "5"})
    page.route(re.compile(r"^http://127\.0\.0\.1:\d+/(?:api|iphone-pwa)(?:/.*)?(?:\?.*)?$"), api)
    page.goto(f"http://127.0.0.1:{server.server_port}/iphone-pwa/practice/voice?lang={lang}")
    page.locator("#dialogue .msg.ai").first.wait_for()
    page.wait_for_timeout(700)
    page.locator("#prompt").fill(question)

    def ask():
        page.wait_for_timeout(1000)
        page.locator("#prompt").press("Enter")
    take.clip(page, "ai", 5.6, ask)
    take.still(page, "ai")
    assert errors == [], errors
    context.close()
    server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("languages", nargs="+", choices=list(SITE_LANG))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--film", required=True, type=Path, help="the project's own film for Lenta, WebM of 720 x 608")
    options = parser.parse_args()
    film = options.film.resolve()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required"])
        for lang in options.languages:
            folder = options.out.resolve() / SITE_LANG[lang]
            folder.mkdir(parents=True, exist_ok=True)
            take = Recorder(folder)
            for scene in (course, recognition, exam, mistakes, lesson, writing, dictionary, phrases, tasks, voice):
                scene(browser, take, lang)
            lenta(browser, take, lang, film)
            rating(playwright, take, lang)
            take.finish(SITE_LANG[lang])
            print(lang, *(f"{file.name}={file.stat().st_size}" for file in sorted(folder.glob("product-*"))))
        browser.close()


if __name__ == "__main__":
    main()
