"""The full-screen advice of a product: its own scene, made of data alone.

One folder in ``app/shop_scenes`` is one scene: ``scene.json`` and its pictures.
The learner's own character, words and numbers are put in here, so a client only
draws what it gets, and a new product needs no release of the apps. The same few
layers and steps are drawn by the web (``shop-scene.js``) and by Android
(``feature/ad/scene``). How to make one: ``.agents/skills/hsk-ai-shop-scene``.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.services.shop_catalog_snapshot import LEARNING_TAGS

ROOT = Path(__file__).resolve().parents[1] / "shop_scenes"
STROKES = Path(__file__).resolve().parents[2] / "android/app/src/main/assets/strokes"
#: What the drawing code of a client must know. A new kind of layer or step raises it.
FORMAT = 1
LANGUAGES = ("uz", "ru", "tj")
MAX_PICTURES_BYTES = 150_000
MAX_SAY, MAX_TIP = 42, 64  # with the learner's own words in it

Colour = Annotated[str, Field(pattern=r"^#[0-9A-F]{6}$")]
Point = tuple[float, float]
Seconds = Annotated[float, Field(ge=0, le=8)]
Name = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,23}$")]
Picture = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,31}\.webp$")]
FACT = re.compile(r"\{([a-z]+[1-3]?)\}")
HANZI = re.compile(r"[\u3400-\u9fff]")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class Step(_Strict):
    """``write`` and ``wipe`` strokes, ``pop`` a mark, ``flip`` a card, ``press`` a ring, ``show`` and ``hide`` anything."""

    do: Literal["write", "wipe", "pop", "flip", "press", "show", "hide"]
    at: Seconds
    lasts: Annotated[float, Field(ge=0.1, le=5)] = 0.3


class _Layer(_Strict):
    steps: tuple[Step, ...] = ()


class ImageLayer(_Layer):
    kind: Literal["image"]
    file: Picture
    box: tuple[float, float, float, float]  # x, y, width, height


class TextLayer(_Layer):
    kind: Literal["text"]
    text: Annotated[str, Field(min_length=1, max_length=24)]
    at: Point  # the middle of the line
    size: Annotated[float, Field(ge=12, le=300)]
    width: Annotated[float, Field(ge=20, le=1000)]  # a longer text is drawn smaller
    ink: Colour


class StrokesLayer(_Layer):
    """The learner's character, written stroke by stroke in its true order."""

    kind: Literal["strokes"]
    id: Name
    box: tuple[float, float, float]  # x, y, side
    ink: Colour
    glow: bool = False


class MarkLayer(_Layer):
    kind: Literal["mark"]
    good: bool
    at: Point


class RingLayer(_Layer):
    kind: Literal["ring"]
    at: Point
    size: Annotated[float, Field(ge=4, le=60)]
    ink: Colour


class CardLayer(_Layer):
    """Two sides turned over; the places on a side are counted from its middle."""

    kind: Literal["card"]
    at: Point
    turn: Annotated[float, Field(ge=-45, le=45)] = 0
    back: tuple[Union[ImageLayer, TextLayer], ...]
    front: tuple[Union[ImageLayer, TextLayer], ...]


class Stop(_Strict):
    """A tool follows the writing of a character or comes to a place at a moment."""

    follow: Name | None = None
    to: Point | None = None
    at: Seconds | None = None

    @model_validator(mode="after")
    def one(self):
        if (self.follow is None) == (self.to is None) or (self.to is None) != (self.at is None):
            raise ValueError("a stop follows a character or names a place and a moment")
        return self


class ToolLayer(_Strict):
    kind: Literal["tool"]
    file: Picture
    area: Point  # width and height
    tip: Point  # where the writing point is, inside the picture
    path: Annotated[tuple[Stop, ...], Field(min_length=1, max_length=8)]


Layer = Annotated[Union[ImageLayer, TextLayer, StrokesLayer, MarkLayer, RingLayer, CardLayer, ToolLayer],
                  Field(discriminator="kind")]


class Words(_Strict):
    uz: str
    ru: str
    tj: str


class Scene(_Strict):
    format: Annotated[int, Field(ge=1, le=FORMAT)]
    products: tuple[Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")], ...]  # the Shop's own product ids
    skill: Literal[LEARNING_TAGS[:5]]  # the difficulty it answers; HSK levels are the product's matter
    say: Words
    tip: Words
    back: tuple[Colour, Colour]
    ink: Colour
    soft: Colour
    button: tuple[Colour, Colour]
    panda: Literal["wave", "think", "read", "write", "point"]
    seconds: Annotated[float, Field(ge=3, le=8)]
    size: tuple[Annotated[float, Field(ge=100, le=1000)], Annotated[float, Field(ge=100, le=1000)]]
    turn: Annotated[float, Field(ge=-15, le=15)] = 0
    layers: Annotated[tuple[Layer, ...], Field(min_length=1, max_length=40)]


@dataclass(frozen=True)
class Facts:
    """What this learner keeps getting wrong. ``words`` are (characters, pinyin, meaning)."""

    char: str = ""
    count: int = 0
    words: tuple[tuple[str, str, str], ...] = ()

    def values(self) -> dict[str, str]:
        found = {"char": self.char, "n": str(self.count) if self.count else ""}
        for number, (zh, pinyin, meaning) in enumerate(self.words[:3], 1):
            found |= {f"word{number}": zh, f"pinyin{number}": pinyin, f"mean{number}": meaning}
        return {name: value for name, value in found.items() if value}


@dataclass(frozen=True)
class Loaded:
    slug: str
    scene: Scene
    rev: str  # of the pictures: their address changes with them, so a phone keeps them for good
    needs: frozenset[str]


class SceneError(ValueError):
    pass


def _light(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, two: str) -> float:
    light, dark = sorted((_light(one), _light(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def _flat(layers) -> list:
    return [item for layer in layers
            for item in (layer, *(_flat((*layer.back, *layer.front)) if layer.kind == "card" else ()))]


def read(folder: Path) -> Loaded:
    """One folder, or :class:`SceneError` with the reason a person can act on."""
    try:
        raw = json.loads((folder / "scene.json").read_text(encoding="utf-8"))
        scene = Scene.model_validate(raw)
    except (OSError, ValueError) as exc:
        raise SceneError(f"{folder.name}: {exc}") from exc

    def need(good: bool, reason: str) -> None:
        if not good:
            raise SceneError(f"{folder.name}: {reason}")

    everything = _flat(scene.layers)
    files = sorted({layer.file for layer in everything if layer.kind in ("image", "tool")})
    there = sorted(path.name for path in folder.iterdir() if path.name != "scene.json")
    need(files == there, f"pictures named {files}, in the folder {there}")
    pictures = [(folder / name).read_bytes() for name in files]
    need(all(data[:4] == b"RIFF" and data[8:12] == b"WEBP" for data in pictures), "a picture is not WebP")
    need(sum(map(len, pictures)) <= MAX_PICTURES_BYTES, "the pictures are heavier than 150 KB together")

    texts = [*scene.say.model_dump().values(), *scene.tip.model_dump().values(),
             *(layer.text for layer in everything if layer.kind == "text")]
    need(not any(HANZI.search(text) for text in texts), "a character is written into the scene; use {char} or {word1}")
    needs = {name for text in texts for name in FACT.findall(text)}
    written = {layer.id: layer for layer in everything if layer.kind == "strokes"}
    if written:
        needs.add("char")
    allowed = {"char", "n", *(f"{kind}{number}" for kind in ("word", "pinyin", "mean") for number in (1, 2, 3))}
    need(needs <= allowed, f"unknown facts {sorted(needs - allowed)}")
    need(bool(needs & {"char", "word1"}), "the learner's own character or word is not on it")
    for lines, limit in ((scene.say, MAX_SAY), (scene.tip, MAX_TIP)):
        for language, text in lines.model_dump().items():
            need(0 < len(FACT.sub("你好", text)) <= limit, f"{language}: a line is empty or longer than {limit}")
            need({name for name in FACT.findall(text)} == {name for name in FACT.findall(lines.uz)},
                 f"{language}: the learner's facts differ from UZ")

    need(all(contrast(scene.ink, back) >= 4.5 and contrast(scene.soft, back) >= 3 for back in scene.back),
         "the words are hard to read on this background")
    need(contrast("#FFFFFF", scene.button[1]) >= 4.5 and contrast("#FFFFFF", scene.button[0]) >= 2.5,
         "white words are hard to read on the button")

    width, height = scene.size
    for layer in scene.layers:
        spots = {"image": lambda: [(layer.box[0], layer.box[1]), (layer.box[0] + layer.box[2], layer.box[1] + layer.box[3])],
                 "strokes": lambda: [(layer.box[0], layer.box[1]), (layer.box[0] + layer.box[2], layer.box[1] + layer.box[2])],
                 "tool": lambda: [stop.to for stop in layer.path if stop.to]}.get(layer.kind, lambda: [layer.at])()
        need(all(-1 <= x <= width + 1 and -1 <= y <= height + 1 for x, y in spots), f"a {layer.kind} stands outside the picture")
        if layer.kind == "tool":
            need(all(stop.follow is None or stop.follow in written for stop in layer.path), "a tool follows nothing")
    moves = {"strokes": {"write", "wipe"}, "mark": {"pop"}, "ring": {"press"}, "card": {"flip"}}
    for layer in everything:
        for step in getattr(layer, "steps", ()):
            need(step.do in moves.get(layer.kind, {"show", "hide"}), f"a {layer.kind} cannot {step.do}")
            need(step.at + step.lasts <= scene.seconds, "a step ends after the scene")
    need(all(any(step.do == "write" for step in layer.steps) for layer in written.values()), "a character is never written")

    rev = hashlib.sha256(b"".join(name.encode() + data for name, data in zip(files, pictures))).hexdigest()[:16]
    return Loaded(folder.name, scene, rev, frozenset(needs))


@lru_cache(maxsize=1)
def library() -> dict[str, Loaded]:
    """Every scene of this build. The repository's test reads them all, so a broken one never ships."""
    return {folder.name: read(folder) for folder in sorted(ROOT.iterdir()) if folder.is_dir()}


def of_product(ref: str) -> Loaded | None:
    return next((item for item in library().values() if ref in item.scene.products), None)


def picture(rev: str, name: str) -> Path | None:
    """The file behind an address, or None. Only pictures of a known scene are served."""
    for item in library().values():
        if item.rev == rev and any(getattr(layer, "file", None) == name for layer in _flat(item.scene.layers)):
            return ROOT / item.slug / name
    return None


def strokes_of(char: str) -> dict[str, Any] | None:
    try:
        data = json.loads((STROKES / f"{ord(char)}.json").read_text(encoding="utf-8")) if len(char) == 1 else None
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not data.get("strokes") or len(data["strokes"]) != len(data.get("medians") or ()):
        return None
    return {"strokes": data["strokes"], "medians": data["medians"]}


def _plain(layer, facts: dict[str, str], rev: str, *, glyph: bool = False) -> dict[str, Any]:
    if layer.kind == "text" and layer.text == "{char}" and glyph:
        # The same hand as the written one: its strokes, there from the start.
        side = layer.size * 1.15
        return {"kind": "strokes", "id": "still", "ink": layer.ink, "glow": False, "steps": [],
                "box": [layer.at[0] - side / 2, layer.at[1] - side / 2, side]}
    made = layer.model_dump(mode="json", exclude_none=True)
    if layer.kind == "text":
        made["text"] = FACT.sub(lambda found: facts[found[1]], layer.text)
        made["hanzi"] = bool(HANZI.search(made["text"]))
    if "file" in made:
        made["url"] = f"/shop-scenes/{rev}/{made.pop('file')}"
    if layer.kind == "card":
        made |= {side: [_plain(item, facts, rev) for item in getattr(layer, side)] for side in ("back", "front")}
    return made


def ready(item: Loaded, facts: Facts, *, language: str) -> dict[str, Any] | None:
    """The scene with this learner's own facts in it, or None when a fact is missing."""
    values, scene = facts.values(), item.scene
    if not item.needs <= values.keys():
        return None
    drawn = any(layer.kind == "strokes" for layer in scene.layers)
    strokes = strokes_of(facts.char) if drawn else None
    if drawn and strokes is None:
        return None
    language = language if language in LANGUAGES else "tj"
    fill = lambda text: FACT.sub(lambda found: values[found[1]], text)  # noqa: E731
    return {"id": item.slug, "format": scene.format, "say": fill(getattr(scene.say, language)),
            "tip": fill(getattr(scene.tip, language)), "back": list(scene.back), "ink": scene.ink, "soft": scene.soft,
            "button": list(scene.button), "panda": scene.panda, "seconds": scene.seconds, "size": list(scene.size),
            "turn": scene.turn, "layers": [_plain(layer, values, item.rev, glyph=bool(strokes)) for layer in scene.layers],
            **({"glyph": strokes} if strokes else {})}
