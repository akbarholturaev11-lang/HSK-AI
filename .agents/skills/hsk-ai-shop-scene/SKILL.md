---
name: hsk-ai-shop-scene
description: "Makes the full-screen advice for one product of HSK AI Shop: the learner's own problem, how this product solves it, the real product card. Use when the owner adds a product to the Shop, asks for its screen, or asks to change one."
---

# HSK AI · the advice screen of a product

One product, one screen of its own. The owner approved the look and the formula on 2026-12-28 and refused a single
screen for all goods: shown the same every time, it reads as an advertisement. **A product without its own screen is
not shown to learners.** Plan and reasons: `openspec/changes/one-ad-order`.

Three approved samples stand in `approved-samples.webp` beside this file; their products and prices are made up, and
the cross on them was taken away later the same day.

A screen is data, not code: one folder in `app/shop_scenes`. The web (`shop-scene.js`) and Android (`feature/ad/scene`)
draw the same folder, so a new product needs a deploy of the server and **no release of the app**.

## 1. The formula: three zones, top to bottom

**1. The pain and the way out.** A headline and one line under it, understood at one glance.

- The headline names *this learner's* problem with their own character, word or number: «你»da 4 marta adashdingiz.
  At most two lines, about 30 letters.
- The line under it is the way out as an action, not praise of the product: Katakka 10 marta yozing. At most two lines.
- Only facts the server has. No «worst», no blame, no promise of a level or a term, no «sale», no exclamation about price.

**2. The process of solving it.** One large picture of the product *at work on this learner's problem*, not the goods on
a white background: their character repeated in the notebook, their three words on the cards, their character glowing
on the board. The learner has to see what they will do with it without reading.

- **It moves** (owner, 2026-12-28): one short process from the mistake to the success, 5 to 7 seconds, once; then it
  rests on the solved state. The approved ones: the wrong character gets a red cross, the pencil writes it right, stroke
  by stroke in the true order, and green ticks appear; three cards are remembered one after another; the board is
  written, wiped with one press and written again.
- The movement tells the use of the product. Nothing blinks, shakes or moves for attention, there is no sound, and the
  headline and the buttons stand still. With reduced motion on the phone the solved state is shown at once.
- Exactly what the product really does. Never draw a function it does not have.
- Our one canonical Panda looks at the work from the lower right corner. It is not in the middle and sells nothing.
- One mood for one product: its own background and its own button colour, unlike the neighbouring products.

**3. The real card and the choice.** The Shop's own photo, name and price, then two buttons.

- Photo, name and price come from the Shop's catalogue. Never type them into a screen, never invent them.
- The first button opens the product's own seller and says which: «LakLak'da ko'rish» goes straight to its page at
  laklak.tj, «Do'konda ko'rish» to its page in our Shop. The server writes the button and the address
  (`product_page`, `seller_button`); a product with the address of the other seller is not shown.
- «Bepul mashq qilaman» opens free practice of the same problem while today's practice is open. «Keyinroq» closes at
  once and is always there. There is no cross: two buttons for one thing are one too many (owner, 2026-12-28).

## 2. Which problem a product answers

| Its tag in the Shop | The learner's facts | Can stand in zone 2 |
|---|---|---|
| `writing`, `characters` | characters written or recognised wrongly | one character |
| `vocabulary` | words answered wrongly | one to three words with pinyin and translation |
| `grammar` | sentences built wrongly | one short sentence |
| `pronunciation`, `listening` | syllables said or heard wrongly | one syllable with its tone |

A product that answers none of these gets no screen. Tell the owner instead of stretching a reason.

## 3. Adding one

1. Read the product in the Shop: what it is, its tag, photo, price, titles. No photo or no price: stop and say so.
2. Write zone 1 in UZ, RU and TJ together, natively, not word for word. `{char}`, `{n}` and `{words}` mark the
   learner's facts.
3. Draw zone 2 without any character on it, as a transparent picture of at most 150 KB, and mark the places where the
   app writes the learner's own character or words: position, size, turn, colour. So one picture serves every learner,
   and a new product needs no new version of the apps.
   Layers, from the lowest: `image`, `text`, `strokes` (the learner's character), `mark` (cross or tick), `ring` (a
   pressed button), `card` (two sides), `tool` (a pencil that follows the writing). Movement is said as `steps` with
   `at` and `lasts` in seconds: `write` and `wipe` for `strokes`, `pop` for `mark`, `press` for `ring`, `flip` for
   `card`, `show` and `hide` for the rest. If a product needs a kind that does not exist, tell the owner: that one needs
   a new `FORMAT`, and an installed app skips it until its release.
4. Put the WebP pictures and one `scene.json` into `app/shop_scenes/<name>`; copy the nearest existing folder. Leave
   `products` empty: such a scene is tested but no learner sees it. Then
   `python scripts/shop_scene.py check` says what is wrong in plain words.
5. Look at it: `python scripts/shop_scene.py preview <name> --lang uz --out scene.html`, all three languages at 390 and
   320 px, with a wide character (`--char 赢`) and a simple one (`--char 一`); then on Android. Nothing may be cut off or
   cover a character. Add the name to `SCENES` in `tests/e2e/test_shop_scene_web.py`.
6. Show the owner the picture. Only after their «yes» put the Shop's product id into `products`.

## 4. Before showing it

- Watch the movement twice. If it does not say by itself what to do with the product, change it.
- Cover zone 3 with a hand. Zones 1 and 2 alone must say what hurts and what helps.
- Put it beside the other products. If only the photo differs, it is not finished.
- Read zone 1 aloud once. If it needs a second reading, shorten it.

Sale, price, stock and delivery stay in the Shop. When a card appears, how often and to whom is decided by the server
alone (`one-ad-order`): a repeated problem, Tajikistan, 3 days between cards, 7 days for the same product.
