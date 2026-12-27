---
name: hsk-ai-shop-scene
description: "Makes the full-screen advice for one product of HSK AI Shop: the learner's own problem, how this product solves it, the real product card. Use when the owner adds a product to the Shop, asks for its screen, or asks to change one."
---

# HSK AI · the advice screen of a product

One product, one screen of its own. The owner approved the look and the formula on 2026-12-28 and refused a single
screen for all goods: shown the same every time, it reads as an advertisement. **A product without its own screen is
not shown to learners.** Plan and reasons: `openspec/changes/one-ad-order`.

Three approved samples stand in `approved-samples.webp` beside this file; their products and prices are made up.

The screens are planned, not built yet: until tasks 3 and 4 of that plan are done, only draw and show them.

## 1. The formula: three zones, top to bottom

**1. The pain and the way out.** A headline and one line under it, understood at one glance.

- The headline names *this learner's* problem with their own character, word or number: «你» 4 marta xato yozildi.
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
- «Do'konda ko'rish» opens the product. «Bepul mashq qilaman» opens free practice of the same problem and is always
  there. The cross closes at once, with no countdown.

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
   Say the movement as steps with a start and a length: `write` (a character stroke by stroke, the tool follows its
   tip), `flip`, `mark` (cross or tick), `wipe`, `press`. The apps already hold the stroke order of the characters. If a
   product needs a step that does not exist, tell the owner: that one needs a release.
4. Put the picture and one `scene.json` into the product's folder.
5. Look at it in all three languages at 390 and 320 px, with the longest word and with the shortest, on the web and on
   Android. Nothing may be cut off or cover a character.
6. Show the owner the picture. Only their «yes» brings it to learners.

## 4. Before showing it

- Watch the movement twice. If it does not say by itself what to do with the product, change it.
- Cover zone 3 with a hand. Zones 1 and 2 alone must say what hurts and what helps.
- Put it beside the other products. If only the photo differs, it is not finished.
- Read zone 1 aloud once. If it needs a second reading, shorten it.

Sale, price, stock and delivery stay in the Shop. When a card appears, how often and to whom is decided by the server
alone (`one-ad-order`): a repeated problem, Tajikistan, 3 days between cards, 7 days for the same product.
