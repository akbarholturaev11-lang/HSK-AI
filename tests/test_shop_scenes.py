"""The folders of app/shop_scenes: everything a person can get wrong is refused before it ships."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from app.services import shop_scenes
from app.services.shop_scenes import Facts, SceneError

LEARNER = Facts("你", 4, (("学习", "xuéxí", "o'qimoq"), ("时间", "shíjiān", "vaqt"), ("朋友", "péngyou", "do'st")))


class ShippedScenesTests(unittest.TestCase):
    def test_every_scene_is_whole_and_speaks_three_languages(self):
        self.assertGreaterEqual(len(shop_scenes.library()), 3)
        for slug, item in shop_scenes.library().items():
            for language in shop_scenes.LANGUAGES:
                with self.subTest(scene=slug, language=language):
                    made = shop_scenes.ready(item, LEARNER, language=language)
                    text = json.dumps(made, ensure_ascii=False)
                    self.assertNotRegex(text, r"\{[a-z]+\d?\}")
                    self.assertLess(len(text), 24_000, "the answer of the server stays small")
                    self.assertNotIn(".webp", text.replace(f"/shop-scenes/{item.rev}/", "").replace(".webp", "", text.count("/shop-scenes/")))
                    # The product, the price and the button to the Shop are the Shop's and the app's, not the scene's.
                    self.assertFalse({"price", "photo_url", "link_url", "title"} & made.keys())

    def test_no_product_has_two_screens(self):
        refs = [ref for item in shop_scenes.library().values() for ref in item.scene.products]
        self.assertEqual(len(refs), len(set(refs)))

    def test_the_learners_own_character_is_written_with_its_true_strokes(self):
        made = shop_scenes.ready(shop_scenes.library()["writing-notebook"], LEARNER, language="uz")
        self.assertEqual("«你»da 4 marta adashdingiz", made["say"])
        self.assertEqual(7, len(made["glyph"]["strokes"]))
        self.assertEqual(7, len(made["glyph"]["medians"]))

    def test_a_missing_fact_means_no_scene(self):
        library = shop_scenes.library()
        self.assertIsNone(shop_scenes.ready(library["blank-cards"], Facts("你", 4, LEARNER.words[:2]), language="uz"))
        self.assertIsNone(shop_scenes.ready(library["writing-notebook"], Facts(words=LEARNER.words), language="uz"))
        self.assertIsNone(shop_scenes.ready(library["writing-notebook"], Facts("㐀", 4), language="uz"), "no strokes known")

    def test_only_pictures_of_a_scene_are_served(self):
        item = shop_scenes.library()["writing-notebook"]
        self.assertEqual("pencil.webp", shop_scenes.picture(item.rev, "pencil.webp").name)
        for rev, name in ((item.rev, "scene.json"), (item.rev, "../scene.json"), ("0" * 16, "pencil.webp"), (item.rev, "board.webp")):
            self.assertIsNone(shop_scenes.picture(rev, name))


class ToolTests(unittest.TestCase):
    """What a person runs when they add a product."""

    def test_the_check_passes_and_a_preview_needs_no_server(self):
        from scripts import shop_scene as tool

        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(0, tool.main(["check"]))
        self.assertEqual(len(shop_scenes.library()), said.getvalue().count("ok     "))
        for slug in shop_scenes.library():
            made = tool.page(slug, "ru")
            self.assertNotIn("/shop-scenes/", made)
            self.assertNotRegex(made, r'(src|href)="(https?:|/)')
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(1, tool.main(["preview", "writing-notebook", "--char", "㐀", "--out", "never-written.html"]))
        self.assertIn("sample facts are not enough", said.getvalue())


class BrokenSceneTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "copy"
        shutil.copytree(shop_scenes.ROOT / "writing-notebook", self.folder)
        self.data = json.loads((self.folder / "scene.json").read_text(encoding="utf-8"))

    def refused(self, reason, change):
        data = json.loads(json.dumps(self.data))
        change(data)
        (self.folder / "scene.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(SceneError, reason):
            shop_scenes.read(self.folder)

    def test_every_mistake_a_person_can_make_has_its_own_words(self):
        self.assertEqual("copy", shop_scenes.read(self.folder).slug)
        for reason, change in (
            ("tj", lambda d: d["say"].pop("tj")),
            ("longer than", lambda d: d["say"].update(ru="Ошибок в «{char}» уже очень много, целых {n}, это надо исправить")),
            ("facts differ", lambda d: d["say"].update(tj="Дар «{char}» хато")),
            ("written into the scene", lambda d: d["say"].update(uz="«你»da {n} marta, {char}")),
            ("unknown facts", lambda d: [d["say"].update({k: v + " {name}" for k, v in d["say"].items()})]),
            ("outside the picture", lambda d: d["layers"][2].update(at=[500, 50])),
            ("cannot flip", lambda d: d["layers"][2].update(steps=[{"do": "flip", "at": 1}])),
            ("ends after the scene", lambda d: d["layers"][-2].update(steps=[{"do": "pop", "at": 6.9}])),
            ("follows nothing", lambda d: d["layers"][-1]["path"].append({"follow": "nine"})),
            ("in the folder", lambda d: d["layers"][0].update(file="other.webp")),
            ("hard to read on this", lambda d: d.update(ink="#EEDDBB")),
            ("hard to read on the button", lambda d: d.update(button=["#FFE070", "#F0C040"])),
            ("extra", lambda d: d.update(price="25 somoniy")),
            ("format", lambda d: d.update(format=shop_scenes.FORMAT + 1)),
        ):
            with self.subTest(reason=reason):
                self.refused(reason, change)

    def test_a_heavy_picture_is_refused(self):
        with (self.folder / "pencil.webp").open("ab") as picture:
            picture.write(b"\0" * shop_scenes.MAX_PICTURES_BYTES)
        with self.assertRaisesRegex(SceneError, "150 KB"):
            shop_scenes.read(self.folder)


if __name__ == "__main__":
    unittest.main()
