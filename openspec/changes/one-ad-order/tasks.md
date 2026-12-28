# Tasks

A checkbox records verified local evidence only. Merge, deploy, a setting in production and a release need the owner's separate word.

## 1. Ordinary ads on the server (stage A)

- [x] 1.1 Take turns in `AdPlacementService` for `next_ad` and the Android list. Verify: `tests/test_ad_placement_service.py`, three ads and three openings give three ads.
- [x] 1.2 Pass the platform in the Android listing. Verify: an ad for `pwa` is absent on Android; a counted view reaches the daily number.
- [x] 1.3 Check the report of a PWA view by permission, not by a second choice. Verify: two devices, both views counted; a foreign, inactive or other-platform ad is still refused.
- [x] 1.4 Add `after_first_limit` to the place's rule, read from `limit_hit`. Verify: absent keeps today's answer; on, with and without a reached limit, on the three transports.
- [x] 1.5 Measure the new reads on real PostgreSQL with a large table. Verify: the plan uses the existing indexes; times are written in the pull request. Local PostgreSQL 15 with 600 000 and 400 000 rows: 1.6 ms and 4.2 ms for the busiest account, 0.04 ms for an ordinary one.

## 2. Ordinary ads in the admin and on Android (stage A)

- [x] 2.1 One switch in the Admin PWA place editor, made of the editor's own switch row (its Penpot board could not be opened). Verify: the signed save path, an older cached editor keeps the stored value, the signed save in Chromium at 1280 and 390 px.
- [x] 2.2 Reproduce the Android centre ad over an open celebration in a test; if it happens, make the ad wait. Verify: the test fails before and passes after; an emulator run.
- [x] 2.3 Prove on the web that the centre ad waits for a celebration, the goal for the year and the study question. Verify: Chromium and WebKit, `tests/e2e/test_centre_ad_web.py`; five of its cases fail on the page before this change.
- [x] 2.4 The look of an ad on the web and Android. Verify: `tests/e2e/test_centre_ad_web.py` at 390 and 320 px in Chromium and WebKit; on an emulator the picture, the video, the sound, the link, Back and the counted seconds. The end of a lesson was opened on the web only.
- [x] 2.5 Videos of any shape and length stay whole, and the button says the admin's words. Verify: `tests/test_course_ad_media.py` with a real ffmpeg, the colours of all four edges; three shapes on the iPhone page and on an emulator; 64 characters at 320 px.

## 3. The Shop card on the server (stage B)

- [x] 3.1 Migration: nullable `offer_ref` on `course_ad_views`. Verify: up, down and up on PostgreSQL 15 with 5 000 rows present; the way down is refused while a Shop view exists.
- [x] 3.2 The learner's repeated skills, the ranked products and the call of `decide`; the country by `phone_place` and any other sign the product already holds (owner, 2026-12-28). Verify: every NO_SHOW reason, both Shop sources off and on, another level, a missing title.
- [x] 3.3 `next_offer`: Shop, ordinary ad, nothing; the shared daily number; the `offers=1` client mark; the report of a shown card. Verify: every scenario of the spec; the lesson's answer is unchanged when the Shop part fails.
- [x] 3.4 Count Shop cards apart from ordinary ads in the admin's view totals. Verify: the analytics and monitoring registries.
- [x] 3.5 The folder of a product's screen, its check and a preview at 390 and 320 px in three languages; `photo` and `price` as optional fields of the signed catalogue. Verify: a wrong or missing language, a place outside the picture, a heavy picture and an unknown product are refused; today's catalogue is still accepted.

## 4. The Shop card on the screens (stage B)

- [x] 4.1 Draw the screens of three products and show them to the owner. Approved on 2026-12-28 with the three-zone formula; the rules are in `.agents/skills/hsk-ai-shop-scene/SKILL.md`. The same day the owner asked for a moving process; a moving sample was made. The three products and their prices were samples.
- [x] 4.2 Web: Telegram and PWA, with the movement at a steady frame rate. Verify: `tests/e2e/test_shop_scene_web.py` in Chromium and WebKit at 390 and 320 px in three languages: the seller's own page, «Later», one Back, a picture that does not come, the next step after closing.
- [x] 4.3 Android Direct and, since the owner's word on 2026-12-28, Google Play. Verify: `AdViewModelTest`, `SceneClockTest`, both builds, an emulator with Android 15: a whole lesson, its celebration, then the screen; both sellers' pages; the second showing without a request for a picture; the way back to the course.
- [x] 4.4 Every button of a product opens its own seller, LakLak or the Shop, on the advice screen and under the lesson's video; its words are «Do'konda ko'rish» for both (owner, 2026-12-28). Verify: both sellers, three languages, three transports; an address of the other seller gives no button.
- [x] 4.5 The rules for adding a product, `scripts/shop_scene.py check` and `preview`. Verify: `tests/test_shop_scenes.py`.
- [x] 4.6 A lost request, picture or scene reaches the owner's Inbox. Verify: the four monitoring chains on PostgreSQL; the lesson goes on in each case.

## 5. Acceptance

- [ ] 5.1 The full Python suite, guards, Android unit tests and required CI.
- [ ] 5.2 A real iPhone and Telegram by the owner; a real Android phone when there is one.
- [ ] 5.3 One real Shop product end to end after the bridge is on.
- [ ] 5.4 The Shop's part, in its own repository: photo, price and LakLak's own product page in the signed catalogue, and the first product on sale.
