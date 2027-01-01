# Design

Affected clients: Telegram Mini App and iPhone PWA (one shared page), Android Direct and Play. Desktop is frozen and only has to keep working.

## Shared rules

- **The server decides, the client draws.** New screens travel as the course home's `moment` or beside a finished lesson, like ALR-15 to ALR-35. A client that does not know a `kind` ignores it; this is tested for the web and Android before anything opens.
- **State lives in `moment_state`.** Counts and days go into small blocks of their own, like `optin`. The single `pending` slot is not used: a second moment written there replaces the first one.
- **Switches** follow `course_streak_journey.is_open`: `<NAME>_ENABLED` (default `False`) and `<NAME>_ALLOWLIST` (canonical user IDs, works while the switch is off).
- **One extra window at a time.** None of these opens over a lesson, a sheet, a deep link, onboarding, an ad or another moment. At a lesson's end the order is: result, the day's own moment, chest, reminder or widget ask, then the promise of R4. If an ask is there, R4 waits for the next day.
- **Reports are the existing `MomentAck`** on the three preferences calls. A repeated or late report changes nothing.
- **Look.** Follow `.agents/skills/hsk-ai-ui/SKILL.md`: the layout and rhythm of the existing moments, the canonical Panda, our colours, one main button, short copy, no text that repeats what the screen shows. New sounds are not needed; use the existing cues.
- **Copy** goes into the canonical catalogs in UZ, RU and TJ together and is then generated. The Uzbek lines below are proposals that give the sense; RU and TJ say the same and are no longer. The owner reads all three on the pictures before a switch opens.
- **No new entry** appears on the course, in Practice or in the bottom menu, so the «Yangi» label is not needed.
- **Privacy.** The repository is public: no usage numbers, no user IDs, no material of the reference app in code, tests, commits or the PR.

## R1 and R2. The first lesson that was left

Switch: `COURSE_FIRST_LESSON_RETURN_*`, one for both parts, because they are one story to the learner.

**Who.** One helper answers for both parts, `first_lesson_left(session, profile, now)` in `course_lesson_start_grant.py`:

1. `profile.xp_total == 0` and no `last_activity_date`. This costs nothing and ends the question for everybody who ever finished anything, so the map gets no query for an ordinary learner.
2. The learner's last start: its time, level, lesson and whether it was Starter 0. No start means the learner never opened a lesson, and neither part speaks to them.

**One record of the start for every host.** What exists today is not enough by itself: `v3_lesson_authorized_start` is renewed at every opening but is written only for the web; `android_lesson_started` is written once a UTC day and is not renewed, so "30 minutes ago" would be wrong after a second opening; Starter 0 on Android is recorded nowhere, because `AndroidCourseService.foundation` only hands it out. Therefore the server keeps one row for each account in the existing `course_miniapp_events`, renewed at every opening like `remember_authorized_lesson_start`, with a dedupe key of its own. It is written after the access checks of the three lesson starts and of the two Starter 0 reads, only while the switch is open and the account has no XP.

- `has_recent_authorized_lesson_start` must never accept this row as permission to finish a lesson. It selects by dedupe key, so another key is enough; a test proves it.
- The row must not count as study or as a lesson start in any analytics reader.
- Check whether the Android app loads Starter 0 in advance. If it does, record the learner's real opening instead.
- For learners who left before the switch was opened, the three older events are the fallback for this first time only.
- Everything is on the server, so Android versions that are already installed are covered.

**R1, the reminder.** `MessageFacts` gets `left_first_lesson`. `situation()` returns `unfinished` for it before every other kind, during seven local days after the last start; then the ordinary order returns. `POOLS["unfinished"] = 6`. The hour, the consent, the channel, the once-a-day ledger and the way a text is chosen are not touched, and there is no second sender (D38).

The place inside a lesson is kept only on the phone, for seven days. The text therefore never says how much is left. Proposed sense:

| | Title | Body |
|---|---|---|
| v1 | 📖 Darsingiz chala qoldi | Davom etamizmi? |
| v2 | 🐼 Panda sizni kutyapti | Birinchi darsni birga tugatamizmi? |
| v3 | 🔥 Birinchi olov yaqin | Darsni tugatsangiz, seriyangiz boshlanadi. |
| v4 | 👋 Bir kirib o'ting | Boshlagan darsingizni yakunlab qo'yamiz. |
| v5 | 🥟 Issig'ida yeb qo'ying | Boshlagan darsingiz sizni kutyapti. |
| v6 | 🎯 Bitta dars yetadi | Bugun faqat boshlaganingizni tugating. |

The learner may open the app on another phone, so no line promises the kept place either.

Consumers of a kind that must change together: the model's `SITUATIONS`, the migration, the catalogs, `_KEY`, the Admin label (`smartSituationLabels` and its Cyrillic text), the tests that compare them.

**Migration.** Next free number after the current head. It only replaces the check constraint. The downgrade refuses while rows with `unfinished` exist, like `0168`. Rehearse up, down and up on PostgreSQL.

**R2, the question.** Moment `{"kind": "first_lesson", "key": "first-lesson:<local day>", "choices": [...]}` from `home_state`, when the last start is at least 30 minutes old by the server's clock. One showing a local day, three in all, counted in `moment_state["first_lesson"]`. The first finished lesson ends it for ever.

| Row | Shown | Does |
|---|---|---|
| «Davom etaman» | always | opens the same lesson or Starter 0 at the kept place |
| «Osonroq bo'lsin» | a lower selectable level of the same track exists; on the first level, when Starter 0 is not finished | the existing level change and then its current lesson; or the existing Starter 0 |
| «Men buni bilaman» | a higher selectable level of the same track that this learner may open | the existing level sheet with those levels |

Title: «Davom etamizmi?». Panda with a speech bubble on top, three rows with icons, no extra button; the system's back closes it like «Keyinroq».

- The server sends only rows that work. A closed or locked HSK 3.0 level is not offered; access is decided by `CourseTrackService`, not by this screen.
- A level change resets the band to its beginning. This learner has finished nothing, so nothing is lost. A level change does not travel with the moment's report: it goes through the existing track switch of each host (`/api/v3/course-tracks/switch`, its PWA twin and Android's `switch_course_track`). These three requests get one optional field that means "only if nothing was finished yet". `CourseTrackService.change_level` checks it after it has locked the owner's row and answers 409 when XP exists, so a stale screen of a second phone cannot reset real progress; the client then opens the course as it is. Without the field the switch works as before. The moment is reported after the switch has answered.
- **Starter 0 opens by itself** on the web (`finishBootIntents`); on Android only right after onboarding. The question must stand before that; «Davom etaman» then goes on along the same path. A learner who comes through a reminder, a link or «Davom» has already answered: no question, the lesson opens.

`MomentAck.action` gets `easier` and `harder`. Facts: `moment_shown` and `moment_completed` with the kind, the choice and whether it was Starter 0.

## R3. The goal for the year

Switch: `COURSE_YEAR_GOAL_*`.

- **Window:** 27 December to 31 January on the learner's local day. In December the goal is for the next year, in January for the current one.
- **Who:** a learner with at least one finished lesson, not on the first study day.
- **When:** on an idle course home, after every other moment, the year in review and the recap. Shown once; after «Keyinroq» once more, three days later at the earliest; after a promise never again for that year.
- **Screen 1:** «2027-yil uchun maqsad?», five choices of the existing `COURSE_DAILY_MINUTES` (5, 10, 15, 20, 30) with the learner's own marked, main button «Va'da beraman», small «Keyinroq».
- **Screen 2:** the promise as a card, «2027-yilda kuniga 10 daqiqa xitoy tili», main button «Davom etamiz», second «Ulashish» through the existing share. Text only; no picture is made.
- **Saving:** the existing preferences call carries `daily_minutes` and the report `{"key": "year-goal:2027", "action": "goal"}` in one request. A learner's own daily XP goal stays. If the save fails, the screen stays and says so.
- **Kept:** `moment_state["year_goal"] = {"year", "minutes", "day", "shown"}`.

The year in every line comes from the server's key. No year is written into the copy.

## R4. A promise for tomorrow

Switch: `COURSE_TOMORROW_PLEDGE_*`; `COURSE_TOMORROW_PLEDGE_XP` (default 20, 5 to 50).

- **Offer:** in the answer to a finished lesson, `gamification.pledge = {"key": "pledge:<today>", "for": "<tomorrow>", "xp": 20, "double": true|false}`, when this award was the first study of the day, the streak is now 2, 3 or 4, and no freeze was used today.
- **Screen:** the week strip with tomorrow marked, «Ertaga ham kelasizmi?», the reward in one line. Main button «Qila olaman», second «Keyinroq». When tomorrow also counts twice (`double`), the same line says both and the separate line about tomorrow is not shown in that result: one reward, told once.
- **Promise:** the report `goal` stores `moment_state["pledge"] = {"for": <tomorrow>, "xp": 20}`. The XP that was shown is the XP that is given.
- **Kept:** inside `award`, under the row lock it already holds: the first study of that local day, with no freeze used, adds a row `pledge_reward` / `pledge:<day>` to `course_xp_events`. The unique key gives it once. It is never multiplied, moves no streak and is not study: it joins `BONUS_TYPES` and every other place that separates bonuses from study. Any study keeps the promise, not only a lesson, so a Free learner without lessons left can keep it.
- **Next day's result** says «Va'da bajarildi: +20 XP» in one line. A missed promise disappears without a word.
- **Clients** draw the promise last, and not when the same answer carries a reminder or widget ask. A promise that was not drawn is not reported and can come on the next of the three days.

The rule lives in `course_double_xp.py`, which already owns tomorrow's reward.

## R5. Before leaving (Android)

Switch: `ANDROID_LEAVING_SHORTCUT_*`, sent as `leaving_shortcut` inside the existing `home_presence` block.

- **A dynamic shortcut**, not one in the manifest: only a dynamic one can follow the server's switch and the learner's language. It belongs to the enabled launcher alias, so `LauncherIcons` publishes it again after a change of icon; a language change does the same; signing out or a closed switch removes it.
- It opens an internal route of `AppActivity`. No new exported component, no new permission.
- **Screen «Ketmang!»** with the Panda and four rows: «Juda qiyin» → the level sheet; «Eslatmalar ko'p» → our reminder settings; «Joy yetmayapti» → removes downloaded sound and video that can be loaded again and says how much was freed; «Xato bor» → the existing report. Main button «Qolaman». Under it «Baribir o'chirish» opens the system's page of the app, where it can be deleted.
- «Joy yetmayapti» never touches progress, unsent answers, the account, settings or the bundled dictionary. The list of folders is written in the code and tested.
- Events `android_leaving_opened` and `android_leaving_choice` with the row's name only.

Risk: a shortcut called «O'chirish» that opens our screen can look like a trick. It is honest only because the screen really leads to deletion in one tap. The owner decides about it when he opens the switch.

## What the code changed in this design (stage A, 2026-12-27)

The plan was checked against `main`; where they differed, the code was followed.

- **The last start.** `last_lesson_start` takes the newest of the new row and the older events, not the older ones only when the row is missing: a learner can have started after the switch was closed again.
- **Rows that change a level** are offered, and the conditional change is accepted, only while the course has no completed lesson. A skip test completes lessons without XP, so `xp_total == 0` alone is not enough. The refusal is 409 `course_already_started`.
- **A beginner who left Starter 0** gets HSK 1 among the levels of «Men buni bilaman»: Starter 0 comes before HSK 1, so HSK 1 is already "higher".
- **The Admin label** exists only in Uzbek Cyrillic. The catalogs `ui.admin_pwa.*` have one language by the rule in `localization/README.md`; there is no Russian or Tajik place for it.
- **Starter 0 on Android** opens by itself only right after onboarding. At any later opening the course home shows its card, so the question stands on the idle course home and nothing has to be held back. A learner who comes to the current lesson through a reminder, a widget or a link while this question waits goes straight into Starter 0; before, such a visit stopped at the course home.
- **«Keyinroq» on the web** leaves the learner on the course home: a required Starter 0 does not open by itself in that visit. It opens at the next one, as before.
- **The level sheet** opened by «Men buni bilaman» shows only the offered levels: no choice of the HSK version and no note about losing the place, because nothing was finished.
- **The goal for the year** also waits when the same map brings a greeting after a long pause, and on both clients it does not follow another moment on the same day. A promise that was shown before the window closed is still accepted after it.

## Tests that decide

- Rules at their edges on SQLite and PostgreSQL: 29 and 30 minutes, day 7 and 8, the third and fourth showing, 26/27 December, 31 January/1 February, streak 1, 2, 4 and 5, a freeze on the promised day, two awards at once, a changed time zone.
- Switch closed: the map, the lesson answer, the reminder and the number of SQL statements are exactly as before.
- Free, Trial and Pro; Telegram, PWA and Android transports; another account's data never read.
- Browser tests on both web hosts, Chromium and WebKit, UZ/RU/TJ, 320 and 390 px, reduced motion.
- Android unit tests and pictures of the new screens; an unknown `kind` on the shipped client's parser.

## Rollback

Close the switch. No new offer, question or text appears, Smart returns to `daily`, and kept blocks in `moment_state` are ignored. One exception: a promise a learner has already made for tomorrow is still paid, because we gave our word. The migration can stay.
