# Proposal

## Why

Learners are lost mostly before their first finished lesson and in the first four days; from the fifth day in a row most of them come back by themselves. What HSK AI has built so far (goals to 365 days, freezes, monthly quests) helps those who already stay. Owner decision 2026-12-27: take from the reference app what works on the first days, plan it here, and build it in the cloud.

Read on `main` `83692637c`:

- A learner who opened the first lesson and left meets the ordinary course home. Starter 0 simply opens again. Nobody asks whether the level was wrong.
- The reminder such a learner gets is the ordinary `daily` text. The old unfinished-lesson reminder was removed with D38, because Smart is the only study reminder.
- The year in review ends on 31 December and does not ask what the learner wants from the next year.
- The end of a lesson says that tomorrow counts twice, but never asks the learner to come.
- On Android a learner who wants to delete the app meets only the system's own menu.

No existing change covers this. `first-study-day` ends when the first lesson opens; `course-streak-journey` begins when a streak of three days breaks. Evidence and measured shares are in the owner's private notes, because this repository is public.

## What Changes

- **R1. A reminder about the first lesson.** Smart gets one more kind of text, `unfinished`, for a learner who started the first lesson and never finished one. Same sender, same hour, still one a day.
- **R2. A question on the return.** The same learner is asked once a day, three times at most: go on, something easier, or "I know this". Each answer uses what exists: the kept place, the level change, Starter 0.
- **R3. A goal for the year.** From 27 December to 31 January a learner promises minutes a day for the new year and can share the promise. It saves the existing daily minutes.
- **R4. A promise for tomorrow.** After the lesson of the second, third and fourth day of a streak the learner may promise to come tomorrow without a freeze. A kept promise gives 20 XP; a missed one is not mentioned.
- **R5. Before leaving (Android).** Holding the app's icon shows «O'chirish». It opens one screen with four real fixes and an honest way to delete the app.

Each part has its own switch, closed by default, with an allowlist that works while the switch is off.

## Not in this change

| Idea | Why not now |
|---|---|
| A chest that opens in the morning or in the evening | The morning half is what tomorrow's 2× XP already gives. The evening half asks for a second visit on the same day, when a Free learner may have no lesson left: a promise we could not keep |
| A streak alarm that rings like a clock | Needs the exact-alarm and full-screen permissions with a declaration in Play Console, and a real phone to test. Owner's decision first |
| Winning a lost streak back | Built in `course-streak-journey`; it waits for the owner's look and his word to open |
| Predicting who will leave with a model | Too few learners to learn from |
| Energy, a late-evening message, fewer reminders for inactive learners | Decided earlier, not reopened |

## Capabilities

### New Capabilities

- `first-lesson-return`: what a learner who left the first lesson is told and asked.
- `year-goal`: the promise for the new year.
- `tomorrow-pledge`: the promise to come tomorrow and its reward.
- `android-leaving-shortcut`: the screen before the app is deleted.

### Modified Capabilities

None in a synced spec. Smart's schedule, consent, channels and one-a-day rule stay as they are.

## Impact

- **Server:** `course_lesson_start_grant.py`, `course_moments.py`, `course_gamification_service.py`, `course_double_xp.py`, `course_year_review.py` (`home_state`, `BONUS_TYPES`), `smart_reminder_messages.py`, `home_presence.py`, the three preferences adapters. No new service, route, table or scheduler.
- **Migration:** one, for R1 only: the check on `smart_reminder_analysis_situation_monthly.situation` allows `unfinished`. It touches no learner data.
- **Web:** `course-moments.js` and the course catalogs, the same on the Telegram Mini App and the iPhone PWA.
- **Android:** `feature/moments`, the shortcut beside `LauncherIcons`, strings. Learners see it after the next release.
- **Desktop:** unchanged (frozen). Older clients ignore every new field.
- **Not touched:** prices, Pro and Trial rights, the free limits, lesson content, results, the freeze, onboarding, Practice, the bottom menu, ads.
- **Rollback:** close the switch. Nothing has to be undone in the database.
