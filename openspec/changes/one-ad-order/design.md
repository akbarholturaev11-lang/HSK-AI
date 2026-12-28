# Design

## Context

See `proposal.md` for the reasons. `AdPlacementService` already owns the places, the daily number across devices, the platforms and the audience. It is extended; there is no second ad engine (S14.01a).

## Goals / Non-Goals

- One decision on the server; clients show the answer and hold no selling rule.
- Installed apps get the ordinary-ad fixes without an update.
- No call to the Shop or to an AI while a lesson ends: the stored catalogue snapshot is enough.

## Decisions

| Question | Decision | Why |
|---|---|---|
| Who decides | `AdPlacementService.next_offer`, a step before today's `next_ad` | One place, reused by the three transports |
| Order | Shop, then ordinary ad, then nothing | The owner, 2026-12-28 |
| Where the Shop may appear | `lesson_end` only | It is an approved ad place and a result boundary. The home opening is not one (S12.04a) |
| What counts as a repeated difficulty | At least 3 unresolved mistakes of one skill in 30 days, seen on at least 2 different days | One mistake proves nothing. `course_mistakes` holds these facts already. The numbers are constants with a test, tuned later on real answers |
| Which product | A tag of the difficult skill, no tag of another level, on sale, fresh catalogue; then `decide` applies 48 hours, 3 days and 7 days | The rules exist; the caller only gives them real facts |
| Country of a Shop card | The rule of the limit window's video (`phone_place`): the trusted header, else the phone's time zone; a bare UTC+5 counts only with Tajik as the interface language. Task 3.2 adds any other sign the product already holds | The owner, 2026-12-28: use every means we have, without a restriction. No new geo service, no GPS and no new personal data |
| Pro learners | No Shop card. Ordinary ads keep the place's audience setting, which is «free only» unless the owner changes it | The product promises Pro without ads |
| The daily number | One number for the place, counted for both kinds | Requirement S44: a shared ad cap |
| Remembering a shown product | A row of `course_ad_views` with `ad_id` empty and a new nullable column `offer_ref` | The number of the day, the 3 days and the 7 days then read one record and cannot disagree. An analytics event is best-effort, so it cannot hold a cap |
| Turns of ordinary ads | Fewest views by this account in 30 days, then the oldest | Needs no stored pointer; Android takes the first of the list, so the installed app follows it too |
| The first limit | A row `limit_hit` of `conversion_funnel_events` for the account | The engine writes it for every limited action. A missing row only makes ads start later |
| Where the first-limit rule is kept | `after_first_limit` in the place's rule; absent means false | Stored settings behave as before, and the owner turns it on in the admin |
| An open window | The ad waits; learning, streak and Pro notices go first | Web: the page's own queue (`CENTER_AD_PENDING`), let out by `HSKMoments` after its check of the home. Android: one condition, `centerAdTurn`, that also waits for the course to be read |

**The report of a view.** `POST /api/v3/pwa/ad/view` chooses the ad again and refuses any other id. With turns, a view on a second device would change the choice in between and the first view would be lost. The report therefore checks that this ad is allowed for this learner, place and platform, and no longer that it would be chosen again. Telegram and Android already work this way.

**How an ad looks.** Both places use the window of `limit-restore-by-video`. On Android it is one composable (`FilmScreen`) for both uses; on the web `ads.js` repeats its few style rules, because that module also serves pages without the offer's style sheet. The ad's title is not on the picture: a screen reader says it. A video starts silent, since nobody asked for it. A picture is loaded before the window opens, and one that does not load in 4 seconds is left out. At the end of a lesson the web keeps the approved Pro button under the link.

**A whole video.** The upload step keeps the video's own shape, with the shorter side at most 720. Before this change it refused an ordinary 1920×1080 video, because one side came out odd, and it cut a video to the length of a shorter sound.

**The Shop's screen** (owner, 2026-12-28). A full window in three zones: the learner's own problem with the way out; the product at work on that very problem; the Shop's real photo, name and price with the choice. Every product has its own screen, because one screen for all goods reads as an advertisement. A product without a screen, a photo or a price in the learner's language is not offered. The rules of making one are in `.agents/skills/hsk-ai-shop-scene/SKILL.md`.

| Question | Decision | Why |
|---|---|---|
| Where a screen lives | A folder of the product in this repository: `scene.json` and one picture | Reviewed and tested like a lesson; no table, no panel to build |
| How the learner's character gets on it | The picture has no characters; `scene.json` marks places, and each client writes there | One picture for every learner; a new product needs no release of the apps |
| What a client draws | The background, the picture, texts at the marked places, the Panda, the card | The same few parts on the web and Android |
| How the picture moves | Steps in `scene.json`: `write`, `wipe`, `flip`, `pop`, `press`, `show`, `hide`, each with a start and a length. One pass of 5–7 seconds, then the solved state | A few known steps make many different processes. The stroke order is already in the apps (`strokes`), so any learner's character can be written |
| Where the button leads | `product_page` in `shop_recommendation_policy.py`: a LakLak offer only to `laklak.tj/<language>/products/<number>`, the Shop's own only to the Shop's origin; anything else is no address | The owner, 2026-12-28: straight to the seller. One rule for the advice screen and the lesson's video, the same as the Shop's own `isDirectLaklakProductUrl` |
| What the phone keeps | Pictures have an address that changes with them and are kept for good; films play from the 64 MB store of Lenta on Android | Loaded once, then the server only decides whether and what |
| How often the phone asks | The answer carries `again_at`; the place is quiet until then, at most 26 hours | Most openings then cost the server nothing. A new ad may reach a phone up to 6 hours later when there was none before |
| How it is closed | «Later», always; no cross | The owner, 2026-12-28: two buttons for one thing are one too many |
| Where the photo and the price come from | Two new optional fields of the signed catalogue | The Shop owns them. An older catalogue without them stays valid and offers nothing |

**Installed apps.** The Shop card comes in a new field `offer`; `ad` keeps its shape. A client says that it can draw the card (`offers=1`); without that the server skips the Shop and records nothing.

## Risks / Trade-offs

- [The country is unknown] → The server receives no trusted country header. The time zone decides instead; a wrong guess costs one card, never money or Pro.
- [More ads after stage A] → On the web an ad was lost when the course map came before the ad script, or while the HSK 3.0 reminder was undecided. Now it is shown. The daily number in the admin is the owner's brake.
- [A full window on Google Play] → Its policy wants an unasked full-screen ad to be closable within 15 seconds. The owner's number today is 5; the admin allows up to 60, so on Play it has to stay at 15 or less.
- [Few learners qualify] → Expected: the Shop card is rare by design, and ordinary ads fill the place.
- [The new column] → Nullable, no backfill. The old code ignores it, so a rollback of the code is safe.
- [One more query at a lesson's end] → Bounded by the learner's own rows; measured on PostgreSQL before the merge.

## Migration Plan

1. Stage A: ordinary ads. Works for installed apps after a deploy.
2. The owner sets the daily number and the first-limit rule in the admin.
3. Stage B: the Shop card, closed. Android needs a release.
4. The owner opens the Shop after the bridge, one real product and a real phone are checked.

Rollback: the switches first, then the code; the column stays.
