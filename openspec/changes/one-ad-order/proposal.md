# One order for the Shop recommendation and ordinary ads

## Why

The owner asked on 2026-12-28 to bring the ad places under one algorithm: which place, at which moment, how; keep what is approved, fill the gaps. The same day the owner said that the Shop and ordinary ads are not on one level, and that **the Shop goes first**.

Today the two know nothing of each other. The Shop's decision (`shop_recommendation_policy.decide`) is written and tested, and no screen calls it. Ordinary ads have two approved places, with gaps found in the code on `dcf271b05` and proven in a scratch database:

- the centre always serves the oldest ad, so a second one is never seen;
- the Android listing ignores an ad's own platform choice; such an ad is shown there and its view is refused, so the daily number never counts it;
- Android starts ads after the first limit screen, a rule kept on the phone; the web starts at once;
- the centre ad opens before our own windows (year goal, celebration, study question) on Android and on the web, reproduced on an emulator and in both browser engines;
- on the web an ad can be lost for the whole opening when the course map comes before the ad script.

One plan is needed because the server, the web pages, Android and the admin change together. Sources: `AGENTS.md`; `openspec/changes/limit-restore-by-video`; the Shop's `PLAN.md` S12.04a, S14.01a, S14.04a; `NEXTATION.md` NXT-018; requirement S44 in `openspec/changes/unified-admin-control-center`.

## What Changes

- At the end of a lesson the server gives one answer: a Shop product that suits the learner's repeated mistakes, else an ordinary ad, else nothing.
- A Shop card and an ordinary ad share the daily number of the place.
- Ordinary ads take turns: the one this learner has seen least goes first.
- An ad meant for one platform is listed only there, Android included.
- Ordinary ads can wait for the learner's first reached limit, on every platform. The owner sets it for each place in the admin; stored settings keep today's behaviour.
- No ad opens over another window.
- An ad looks like the video that gives a lesson back (owner, 2026-12-28): the picture over the whole window, a ring that becomes the cross, the sound of a video, and the ad's own link when the admin set one.

## Capabilities

### New Capabilities

- `ad-order`: which commercial offer a learner sees, at which moment, and when nothing is shown.

### Modified Capabilities

None.

## Impact

- Server: `ad_placement_service.py`, `shop_recommendation_policy.py`, `shop_catalog_snapshot.py`, `miniapp_ads.py`, `android_features.py`, `pwa_marketing.py`; one nullable column on `course_ad_views`.
- Web: `ads.js`, the lesson end in `course-v3.html`. Android: `MainActivity.kt`, `feature/ad`. Admin PWA: the place editor.
- Telegram Mini App, iPhone PWA, Android Direct and Google Play. The Play rules were read on 2026-12-28 and the owner opened it: goods that are not digital do not use Google's billing (answer 9858738), a full screen is allowed at the end of a content section (12271244), and it must be closable within 15 seconds (9857753); ours closes at once. The video that gives a lesson back stays off Play. Desktop is frozen.

## Not included

The limit window's video and its own order (Shop, then ads), the Pro offer doors, free limits, the Trial, the 20% offer, XP and progress, new ad places, a Shop card after practice or in the profile, clicks on ads.

## Risks and rollback

- An ad must never stand between the learner and the course: any error or delay answers «nothing» and the flow goes on, as today.
- The Shop card is closed by the existing switch `shop_recommendation_policy.enabled`, OFF by default, and by the bridge switch. The first-limit rule is an admin choice. Both are undone without a deploy.
- Turning the Shop on, changing the daily number, a merge and an Android release each need the owner's separate word.
