# Tasks

ALR-42. Mock-up A, sheet 2, approved by the owner on 2026-12-22.

## 1. Before the cards

- [x] 1.1 What exists: Android has a stroke check and a writing screen in the dictionary; the web only animates.
- [x] 1.2 Attribution for the stroke data (Arphic Public License): `assets/licenses/ARPHICPL.TXT` and `strokes-NOTICE.txt`, kept by `tests/test_stroke_data_licence.py`. The 59 characters without strokes stay as they are; nothing in this change needs them.

## 2. Drawing cards

- [x] 2.1 Server: `lesson_plan.writing` behind `COURSE_WRITING_CARDS_*`; tests over every part of the seven courses.
- [x] 2.2 Web: the card, its place, the return of a skipped one; Chromium and WebKit, PWA and Telegram.
- [x] 2.3 Android: the same card on the shared stroke check; unit tests and a touch test on an emulator.
- [ ] 2.4 Owner: a finger test on a real phone, in Telegram and in the iPhone app, before learners get the cards. A part with a Learning Loop plan has no drawing, so no account of that experiment met the cards before it was stopped on 2026-12-29. On that day the owner chose to open them for everybody without this test; it is still to be done.
- [ ] 2.5 Seven days after opening: share skipped, strokes shown, lessons finished with and without a drawing.

## 3. Typing hanzi and syllable blocks

- [x] 3.1 Type a word: device keyboard, exact comparison, a «no pinyin keyboard» way out that brings the ordinary card back.
- [x] 3.2 Syllable blocks: split and distractors, normal and slow audio, prefetch; reuses «I can't listen now» and the listening card's grading.
- [ ] 3.3 Owner: typing on a real phone, in Telegram on iOS and Android and in the iPhone app: the check button stays above the keyboard.

## 4. Later

- [ ] 4.1 Build a character from parts: needs licensed component data for 100–200 characters.

## 5. The same cards in the dictionary (owner, 2026-12-29)

- [x] 5.1 A word of the dictionary has a drawing button on the PWA, in Telegram and on Android. It opens the lesson's own cards: every character along its strokes, then those of four strokes or more from a half. Nothing is graded, sent or stored.
- [x] 5.2 The Android dictionary's own three-round practice gives way to these cards; there is one stroke check and one look.
- [x] 5.3 The actions of a word are icons without words; their names stay for the screen reader.
- [x] 5.4 The lesson's bar, «skip», «check» and answer panel stay in the lesson (owner, 2026-12-30): a finished character gives way to the next one by itself, the last one to the word.
- [ ] 5.5 The owner draws a word with a finger on the phone.
