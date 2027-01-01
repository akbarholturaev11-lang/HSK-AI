"""The public site says numbers and names of the product: they must be the ones of the product.

Not a style check. When a course grows, a level opens or a tab gets another name, this test names the
sentence of localization/public_site/content.py that has become old."""
import json
import re
import unittest
from pathlib import Path

from app.db.models.course_word_mastery import WORD_MASTERY_INTERVALS
from app.public_site.content import PAGES, PUBLIC_STANDARD_TERMS, REFERENCE_PAGES, SITE_DESIGN
from app.services.entitlements import actions
from app.services.entitlements.limits_config import DEFAULT_TRIAL_SETTINGS, LimitConfig
from app.services.entitlements.state import EntitlementState

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app/static/course_v3_data"
CODES = {"uz": "uz", "ru": "ru", "tg": "tj"}
HSK, HSK30 = ("hsk1", "hsk2", "hsk3", "hsk4"), ("nhsk1", "nhsk2", "nhsk3")


def lessons(level):
    return len(json.loads((DATA / f"{level}.json").read_text(encoding="utf-8"))["units"])


def words(file):
    found = re.search(r"WORDS\s*=\s*(\[.*\])\s*;\s*$", (ROOT / "app/static" / file).read_text(encoding="utf-8"), re.S)
    return {word["h"] for word in json.loads(found.group(1))}


def page(code, name):
    """The whole text of one page: its lead and its sections."""
    found = PAGES[f"/{code}/{name}/"]
    return " ".join([found["description"], found["intro"], *(part for section in found["sections"] for part in section)])


class PublicSiteFactsTests(unittest.TestCase):
    def test_lessons_and_words(self):
        old, new = [lessons(level) for level in HSK], [lessons(level) for level in HSK30]
        total = str(sum(old) + sum(new))
        new_words = words("course_v3_data/hsk30-words.js")
        for lang, code in CODES.items():
            with self.subTest(lang=lang):
                hsk, features = page(code, "hsk"), page(code, "guide/features")
                for number in {*old, *new, sum(old), sum(new), len(new_words)}:
                    self.assertRegex(hsk, rf"(?<!\d){number}(?!\d)")
                self.assertIn(total, PAGES[f"/{code}/hsk/"]["description"])
                self.assertIn(total, SITE_DESIGN[lang]["proofs"][0][1])
                for number in (sum(old), sum(new)):
                    self.assertRegex(features, rf"(?<!\d){number}(?!\d)")
        facts = " ".join(body for _, _, body in REFERENCE_PAGES["/knowledge/"]["sections"])
        for said in (f"{sum(old)} lessons", f"{sum(new)} lessons", f"{len(new_words):,} words"):
            self.assertIn(said, facts)

    def test_dictionary_phrases_topics_and_review_days(self):
        # «More than 1600» stays true until the dictionary reaches the next hundred.
        size = len(words("hsk-words.js") | words("course_v3_data/hsk30-words.js"))
        self.assertEqual(size // 100, 16, size)
        ready = json.loads((DATA / "ready-phrases-v1.json").read_text(encoding="utf-8"))
        voice = (ROOT / "app/static/iphone-pwa-voice.html").read_text(encoding="utf-8")
        topics = re.search(r"const topics=\[(.*?)\];", voice, re.S).group(1).count("{id:")
        self.assertEqual(topics, 9)
        days = [day for day in WORD_MASTERY_INTERVALS if day]
        for code, nine in (("uz", "to‘qqiz"), ("ru", "девят"), ("tj", "нӯҳ")):
            with self.subTest(code=code):
                text = page(code, "guide/features")
                self.assertIn("1600", text)
                self.assertIn(str(len(ready["phrases"])), text)
                self.assertRegex(text, rf"(?<!\d){len(ready['categories'])}(?!\d)")
                self.assertRegex(text, ", ".join(map(str, days[:-1])) + rf" \w+ {days[-1]}")
                self.assertIn(nine, text.lower())
                self.assertIn(nine, page(code, "ai-chinese-teacher").lower())

    def test_the_clips_of_the_sections(self):
        ready = json.loads((DATA / "ready-phrases-v1.json").read_text(encoding="utf-8"))
        exams = {file.stem: json.loads(file.read_text(encoding="utf-8")) for file in (DATA / "exams").glob("*.json")}
        self.assertEqual(sorted(exams), list(HSK))
        with_writing = [level for level in HSK if "writing" in {part["key"] for part in exams[level]["sections"]}]
        self.assertEqual(with_writing, ["hsk3", "hsk4"])
        for lang, code in CODES.items():
            names = json.loads((ROOT / f"localization/ui/{code}/course.json").read_text(encoding="utf-8"))["messages"]
            shows = {slot: (title, text) for slot, title, text in SITE_DESIGN[lang]["shows"]}
            with self.subTest(lang=lang):
                for slot, key in (("lenta", "nav.stories"), ("training", "nav.training"), ("phrases", "readyPhrases.title")):
                    self.assertEqual(shows[slot][0], names[key])
                self.assertIn(names["nav.rating"], shows["rating"][0])
                self.assertIn(str(sum(map(lessons, HSK + HSK30))), shows["path"][1])
                self.assertIn("1600", shows["dictionary"][1])
                for number in (len(ready["phrases"]), len(ready["categories"])):
                    self.assertRegex(shows["phrases"][1], rf"(?<!\d){number}(?!\d)")
                self.assertRegex(shows["test"][1], "HSK 1–4.*HSK 3")

    def test_sections_have_the_names_of_the_app(self):
        for code in CODES.values():
            names = json.loads((ROOT / f"localization/ui/{code}/course.json").read_text(encoding="utf-8"))["messages"]
            for tab in ("course", "stories", "training", "rating", "profile"):
                with self.subTest(code=code, tab=tab):
                    self.assertIn(names[f"nav.{tab}"], page(code, "guide/features"))
                    self.assertIn(names[f"nav.{tab}"], page(code, "guide"))
            for key in ("readyPhrases", "mistakes", "foundation.zeroTitle", "streakJourney.freeze"):
                with self.subTest(code=code, key=key):
                    found = names[key].replace("'", "‘")
                    self.assertRegex(page(code, "guide/features").lower(), re.escape(found.lower())[:-1])

    def test_lenta_levels_hold_every_open_series(self):
        # The owner's words (2026-12-27): HSK 1–4 at once, the other series are being prepared.
        stories = [json.loads(file.read_text(encoding="utf-8")) for file in (ROOT / "app/course_content/stories").glob("*.json")]
        levels = {int(level[-1]) for story in stories if not story.get("hidden") for level in story["levels"]}
        for lang, code in CODES.items():
            with self.subTest(lang=lang):
                (said,) = [body for title, body in PAGES[f"/{code}/guide/features/"]["sections"]
                           if title.startswith(("Lenta", "Лента"))]
                first, last = map(int, re.search(r"HSK (\d)–(\d)", said).groups())
                self.assertLessEqual(levels, set(range(first, last + 1)))

    def test_lenta_limits_are_the_defaults_of_the_server(self):
        free, trial = (LimitConfig().limit_for(state, actions.STORY_PART).limit
                       for state in (EntitlementState.FREE, EntitlementState.TRIAL_ACTIVE))
        for lang, rows in PUBLIC_STANDARD_TERMS.items():
            with self.subTest(lang=lang):
                (said,) = [body for title, body in rows if title.startswith(("Lenta", "Лента"))]
                self.assertRegex(said, rf"Free — \D*{free}\D")
                self.assertRegex(said, rf"Trial — \D*{trial}\D")

    def test_the_trial_is_as_long_as_the_server_makes_it(self):
        days = DEFAULT_TRIAL_SETTINGS["days"]
        for code, card in (("uz", "Karta kerak emas"), ("ru", "Карта не нужна"), ("tj", "Корт лозим нест")):
            with self.subTest(code=code):
                (said,) = [body for title, body in PAGES[f"/{code}/guide/subscription/"]["sections"] if card in body]
                self.assertRegex(said, rf"(?<!\d){days}(?!\d)")
