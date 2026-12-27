"""Record the home page clip and stills of hskai.app from the real learner pages.

    python scripts/record_public_site_media.py uz ru tj --out /tmp/site-media

The pages are the ones the PWA serves, with every section of the code open and a mocked server: no account,
no production request. Look at every still and clip, then copy `product-*` to app/static/assets/site-preview
and raise the `?v=` of `product_media()` in app/public_site/render.py.

The seconds are a contract with app/static/public-site-media.js, which changes the Panda behind the hero:
0 map, 1.65 path, 4 new word, 7.5 pronunciation, 10 dialogue, 14.4 the answer of the AI, 20 the end.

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
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.e2e.test_card_shell import START, cards  # noqa: E402
from tests.e2e.test_course_quests_web import STATIC  # noqa: E402
from tests.e2e.test_iphone_pwa_voice_v8 import voice_document  # noqa: E402
from tests.e2e.test_pwa_session_back import LessonPage  # noqa: E402
from tests.e2e.test_training_hub_web import Course  # noqa: E402

WIDTH, HEIGHT = 390, 844
SITE_LANG = {"uz": "uz", "ru": "ru", "tj": "tg"}
PLAN = (("continue_lesson", None, False), ("skill_drill", "characters", False), ("voice_dialog", None, False),
        ("mistake_review", None, False))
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


class FirstDay(Course):
    """The HSK 1 course of a learner who has just begun, with every section of the code open."""

    def map(self):
        self.xp = 0
        payload = super().map()
        course = json.loads((STATIC / "course_v3_data/hsk1.json").read_text(encoding="utf-8"))
        payload.update(units=course["units"], card_shell=2, quests=self.quests(), foundation={
            "id": "starter0_hsk1", "version": 1, "required": False, "completed": False, "status": "optional"})
        payload["user"]["name"] = "HSK AI"
        payload["progress"].update(xp=0, streak=0, completed=0, daily_xp=0)
        payload["today"].update(streak=0, done_xp=0)
        payload["today"]["tasks"][0]["ref"] = "hsk1:1"
        payload["training"] = {"recognition": 12, "pronunciation": 6, "mistakes": 4, "stories": 0}
        return payload


def run(folder, *command):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *command], cwd=folder, check=True)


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
        self.folder, self.clips = folder, []

    def still(self, page, name):
        page.screenshot(path=str(self.folder / f"{name}.png"))

    def clip(self, page, name, seconds, at=None, act=None):
        """Every frame the page draws, each with its own time."""
        session, frames = page.context.new_cdp_session(page), []

        def got(event):
            frames.append((event["metadata"]["timestamp"], base64.b64decode(event["data"])))
            session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
        session.on("Page.screencastFrame", got)
        first = page.screenshot(type="jpeg", quality=96)
        session.send("Page.startScreencast", {"format": "jpeg", "quality": 96, "everyNthFrame": 1})
        began = time.time()
        if act:
            page.wait_for_timeout(at * 1000)
            act()
        page.wait_for_timeout(max(0, (began + seconds - time.time()) * 1000))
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
        self.clips.append(name)

    def finish(self, lang):
        (self.folder / "all.txt").write_text("\n".join(f"file '{name}.mp4'" for name in self.clips), encoding="utf-8")
        run(self.folder, "-f", "concat", "-safe", "0", "-i", "all.txt", "-t", "20", "-c:v", "libx264", "-preset", "slow",
            "-crf", "25", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", "-map_metadata", "-1",
            f"product-{lang}-hero.mp4")
        for name in ("hero", "path", "lesson", "ai"):
            run(self.folder, "-i", f"{name}.png", "-c:v", "libwebp", "-quality", "86", "-map_metadata", "-1",
                f"product-{lang}-{name}.webp")


def course(browser, take, lang):
    it = FirstDay(browser, "pwa", lang=lang, level="hsk1", plan=PLAN, chest=None, opened=0, motion="no-preference")
    it.page.wait_for_timeout(1500)
    take.still(it.page, "path")
    take.clip(it.page, "map", 4.0, 1.65, lambda: it.page.evaluate(SCROLL, 620))
    it.close()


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
    take.clip(page, "word", 3.5)
    page.evaluate("Flow.i = 1; renderFlowCard()")
    page.wait_for_timeout(500)
    take.clip(page, "pronunciation", 2.5)
    take.still(page, "lesson")
    after = cards("meaning_guess", 1)[0]
    page.evaluate(START, [cards("dialog_cloze", 3)[0], after, after])
    page.wait_for_timeout(600)
    take.clip(page, "dialogue", 4.4)
    page.close()


def voice(browser, take, lang):
    greeting, question, answer = AI[lang]

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(STATIC)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, is_mobile=True, has_touch=True)
    context.add_init_script(
        "localStorage.setItem('hsk_voice_pinyin','1');localStorage.setItem('hsk_voice_translation','1')")
    page, errors = context.new_page(), []
    page.set_default_timeout(8000)
    page.on("pageerror", lambda error: errors.append(str(error)))

    def said(row):
        return {"chinese_reply": row[0], "pinyin": row[1], "translation": row[2]}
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
    take.clip(page, "answer", 5.6, 1.0, lambda: page.locator("#prompt").press("Enter"))
    take.still(page, "ai")
    assert errors == [], errors
    context.close()
    server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("languages", nargs="+", choices=list(SITE_LANG))
    parser.add_argument("--out", required=True, type=Path)
    options = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required"])
        for lang in options.languages:
            folder = options.out / SITE_LANG[lang]
            folder.mkdir(parents=True, exist_ok=True)
            take = Recorder(folder)
            for scene in (course, lesson, voice):
                scene(browser, take, lang)
            take.finish(SITE_LANG[lang])
            print(lang, *(f"{file.name}={file.stat().st_size}" for file in sorted(folder.glob("product-*"))))
        browser.close()


if __name__ == "__main__":
    main()
