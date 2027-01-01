"""The advice screens of the Shop's products: check them, or look at one in a browser.

    python scripts/shop_scene.py check
    python scripts/shop_scene.py preview writing-notebook --lang uz --out /tmp/scene.html

``check`` reads every folder of ``app/shop_scenes`` as the server does and names what is wrong. ``preview``
writes one page that needs no server and shows the real web screen with sample facts, a sample price and no
photo of a product. The rules of a scene: ``.agents/skills/hsk-ai-shop-scene/SKILL.md``.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.bot.generated.bot_i18n import bot_message  # noqa: E402
from app.services import shop_scenes  # noqa: E402

STATIC = ROOT / "app/static"
WORDS = {"uz": (("学习", "xuéxí", "o'qimoq"), ("时间", "shíjiān", "vaqt"), ("朋友", "péngyou", "do'st")),
         "ru": (("学习", "xuéxí", "учиться"), ("时间", "shíjiān", "время"), ("朋友", "péngyou", "друг")),
         "tj": (("学习", "xuéxí", "омӯхтан"), ("时间", "shíjiān", "вақт"), ("朋友", "péngyou", "дӯст"))}
PHOTO = "data:image/svg+xml;base64," + base64.b64encode(
    b'<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"><rect width="9" height="9" fill="#D9D2C7"/></svg>').decode()


def check() -> int:
    wrong = 0
    for folder in sorted(path for path in shop_scenes.ROOT.iterdir() if path.is_dir()):
        try:
            item = shop_scenes.read(folder)
        except shop_scenes.SceneError as exc:
            wrong += 1
            print(f"WRONG  {exc}")
        else:
            sold = ", ".join(item.scene.products) or "no product yet: learners never see it"
            print(f"ok     {item.slug} ({item.scene.skill}): {sold}")
    return 1 if wrong else 0


def page(slug: str, language: str, *, char: str = "你", count: int = 4) -> str:
    """One self-contained page: the shipped script and styles with this scene's data in it."""
    item = shop_scenes.read(shop_scenes.ROOT / slug)
    scene = shop_scenes.ready(item, shop_scenes.Facts(char, count, WORDS[language]), language=language)
    if scene is None:
        raise shop_scenes.SceneError(f"{slug}: the sample facts are not enough for it")
    text = json.dumps(scene, ensure_ascii=False)
    for path in (shop_scenes.ROOT / slug).glob("*.webp"):
        text = text.replace(f"/shop-scenes/{item.rev}/{path.name}",
                            "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode())
    messages = json.loads((ROOT / f"localization/ui/{language}/course.json").read_text(encoding="utf-8"))["messages"]
    words = {key: messages[key] for key in ("shopAdvice.later", "shopAdvice.price", "shopAdvice.preorder")}
    offer = {"ref": "laklak:sample", "title": f"Sample: {slug}", "price": "25", "photo_url": PHOTO, "link_url": "https://example.com/",
             "button": bot_message("shopProduct.open", language), "preorder": False}
    script = lambda name: (STATIC / name).read_text(encoding="utf-8").replace("</script", "<\\/script")  # noqa: E731
    return f"""<!DOCTYPE html><html lang="{language}"><head><meta charset="utf-8"><title>{html.escape(slug)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{{margin:0;font-family:system-ui}}
{(STATIC / 'course_v3_data/shop-scene.css').read_text(encoding='utf-8')}</style></head><body>
<button onclick="again()">Again</button><script>{script('assets/characters/hsk-panda-scenes.js')}</script><script>
var WORDS = {json.dumps(words, ensure_ascii=False)}, OFFER = {json.dumps(offer, ensure_ascii=False)}; OFFER.scene = {text.replace('</', '<' + chr(92) + '/')};
function courseMessage(key, other) {{ return WORDS[key] || other; }}
function esc(value) {{ var node = document.createElement("i"); node.textContent = value; return node.innerHTML; }}</script>
<script>{script('course_v3_data/shop-scene.js')}</script><script>
function again() {{ HskShopScene.open(OFFER, {{ may: function () {{ return true; }}, shown: function () {{}}, link: function () {{}}, left: function () {{}} }}); }}
again();</script></body></html>
"""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    todo = parser.add_subparsers(dest="todo", required=True)
    todo.add_parser("check")
    look = todo.add_parser("preview")
    look.add_argument("slug")
    look.add_argument("--lang", choices=shop_scenes.LANGUAGES, default="uz")
    look.add_argument("--char", default="你")
    look.add_argument("--count", type=int, default=4)
    look.add_argument("--out", type=Path, required=True)
    asked = parser.parse_args(argv)
    if asked.todo == "check":
        return check()
    try:
        made = page(asked.slug, asked.lang, char=asked.char, count=asked.count)
    except shop_scenes.SceneError as exc:
        print(f"WRONG  {exc}")
        return 1
    asked.out.write_text(made, encoding="utf-8")
    print(asked.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
