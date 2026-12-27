# Tasks

R1 to R5, owner's order of 2026-12-27. A checkbox records verified evidence only: write the command and its result under the line. Never tick a line for something that was not run.

Two stages, one draft pull request each. Stage B starts only after stage A was reviewed. Merging, opening a switch and an Android release are the owner's decisions.

## 0. Before the first line of code

- [x] 0.1 Read `AGENTS.md`, `AI_RULES.md`, `PROJECT_MEMORY.md`, `localization/README.md`, `docs/PERFORMANCE_PWA_PROGRESSIVE_LOADING.md`, `.agents/skills/hsk-ai-ui/SKILL.md`, and `openspec/changes/` `course-streak-journey`, `course-reminder-optin`, `course-quests-hub`, `first-study-day`, `smart-reminder-sole-sender`.
  - Read completely before the first edit, with `CLAUDE.md`, `NEXTATION.md` and `ANDROID_CONTEXT.md`. Reading has no command to show.
- [x] 0.2 Check every file and name of `design.md` against the current `main`. When something differs, the code is right: correct the design in the same pull request and say so.
  - Every file and name was looked up in the code; what differs is in `design.md`, "What the code changed in this design".
  - `npx @fission-ai/openspec validate early-days-retention --strict`: valid.

## Stage A

### 1. R1 — the reminder

- [x] 1.1 One renewed record of the last start for the three hosts and Starter 0, `last_lesson_start` and `first_lesson_left` in `course_lesson_start_grant.py`; the switch in `app/config.py`.
  - `python -m pytest -q tests/test_early_days_return.py tests/test_early_days_platforms.py` with the PostgreSQL URLs: all pass, see 4.3. The first file covers the record, its edges and the closed switch; the second the real routes of Telegram, PWA and Android, and that the record never lets a lesson be finished.
- [x] 1.2 The kind `unfinished` in `smart_reminder_messages.py`; six texts in the canonical notification catalogs, UZ/RU/TJ, generated.
  - `python3 scripts/i18n_build_all_catalogs.py --check`: 118 artifacts, 0 stale.
  - The texts in the three languages: `docs/learning-retention/early-days/README.md`.
- [x] 1.3 Migration for the situation check; model `SITUATIONS`; the Admin label and its Uzbek Cyrillic, Russian and Tajik text.
  - Migration `0185_smart_unfinished_situation` after `0184_feedback_topic`. The Admin label is written only in Uzbek Cyrillic: `ui.admin_pwa.*` has one language by the rule of `localization/README.md`, so there is no Russian or Tajik text to add.
  - `python -m pytest -q tests/test_admin_pwa_shell.py tests/test_admin_pwa_single_locale.py`: pass. The changed list of texts was not opened in a browser.
- [x] 1.4 Tests: every scenario of the spec, the order of kinds, a retry keeps its text, Telegram, PWA and Android delivery, an Admin custom text still wins, SQLite and PostgreSQL. Migration up, down and up on PostgreSQL.
  - `python -m pytest -q tests/test_smart_reminder_messages.py tests/test_early_days_return.py`: pass on SQLite and on PostgreSQL 16; migration down, refusal with kept rows, and up again are `test_the_migration_only_changes_the_check_and_keeps_the_history`.
  - No real message was sent: delivery is proven up to the sender with synthetic accounts.

### 2. R2 — the question

- [x] 2.1 The moment, its rows and its count in `course_moments.py` and `home_state`; `easier` and `harder` in the three `MomentAck` contracts; the optional condition of the three track switches and its refusal when XP exists.
  - `tests/test_early_days_return.py`, `tests/test_early_days_platforms.py`: pass (4.3).
- [x] 2.2 Web, both hosts: the window in `course-moments.js`, before Starter 0's own opening; back, swipe and Escape close it.
  - `python -m pytest -q tests/e2e/test_early_days_web.py`: 82 passed in Chromium and 82 in WebKit; both hosts, UZ/RU/TJ, 320 and 390 px, reduced motion, back, swipe, Escape and a tap outside.
- [x] 2.3 Android: the same window in `feature/moments`, before `foundation.mustComeFirst` opens Starter 0.
  - `EarlyDaysPlan.kt`, `EarlyDaysSheets.kt`, `CourseViewModel.startAtLevel`. Android opens Starter 0 by itself only after onboarding, so the question stands on the idle course home (`design.md`).
  - Compiled for both flavours; drawn with layoutlib (`docs/learning-retention/early-days/android.jpg`). Not run on an emulator or a phone: this machine has no `/dev/kvm`.
- [x] 2.4 Tests: rules at their edges, the number of statements for an ordinary learner, another account, both web hosts in Chromium and WebKit, Android unit tests; the shipped Android parser ignores the unknown kind.
  - Server and web as above. Statements of an ordinary learner: `tests/test_early_days_return.py` counts them; with the switches closed the counts of the map, the lesson start and the reminder equal those of `main`.
  - `./gradlew testPlayDebugUnitTest testDirectDebugUnitTest --tests "*EarlyDaysPlanTest" --tests "*CourseRefreshQueueTest" --tests "*StudyPreferencesRepositoryTest"`: 8, 13 and 2 tests pass. The version already installed cannot be changed or run here: its parser is set to ignore unknown fields and it draws only the kinds it names; the test proves the same with an unknown kind and unknown fields on the new one.

### 3. R3 — the goal for the year

- [x] 3.1 The offer, the window and the two showings on the server; the key in the three contracts.
  - `tests/test_early_days_return.py`, `tests/test_early_days_platforms.py`: pass (4.3).
- [x] 3.2 Web and Android screens, the existing share, the failed save.
  - `tests/e2e/test_early_days_web.py` (saved in one request, a failed save stays, share only by a tap); Android `StudyPreferencesRepositoryTest` and the pictures.
- [x] 3.3 Tests: days at the edges in three time zones, December and January, a daily goal set by hand, the year in review first.
  - `tests/test_early_days_return.py`: 26 and 27 December, 31 January and 1 February in three time zones, a daily XP goal set by hand, the year in review first.

### 4. Finish stage A

- [x] 4.1 Analytics and monitoring registries, `PROJECT_MEMORY.md`, the impact statement of the pull request.
  - `python scripts/check_analytics_coverage.py --base origin/main --head HEAD --mode pull_request`: registry valid, 127 projection keys, 24 flows.
- [x] 4.2 Pictures of every new screen in UZ, RU and TJ at 320 and 390 px, web and Android, in `docs/learning-retention/early-days/`.
  - `docs/learning-retention/early-days/`: web, Android and Android with a large font. The level sheet on Android is the existing one with fewer levels and has no picture.
- [ ] 4.3 The affected server, web and Android suites; what fails on `main` too is named with proof. Draft pull request, required CI green. Stop and report.
  - Server, everything outside the browser: `python -m pytest -q -n 4 --ignore=tests/e2e tests`: 7206 passed, 1554 skipped, 4 failed. Three were this change's: `tests/test_hsk30_switch_ui_contract.py` names the exact signatures of the track switch and of the Android level sheet, and the code had changed them. The code went back to those signatures; the test was not touched. The fourth, `tests/test_one_panda.py`, fails on `main` (`1539fe50`) in the same way: a picture in `docs/smart-reminders/device-qa-20261224/` that this change does not touch.
  - After that repair, all server tests that read the page, the module or the Android sources: 1230 passed, 68 skipped, 2 failed: the same picture, and `tests/test_pwa_browser_auth.py::…::test_pwa_live_voice_requires_origin_cookie_csrf_flag_and_session_owner`, which allows itself two seconds and ran beside two browsers; alone it passes in 1.8 s. Neither the test nor the voice code is changed here.
  - PostgreSQL 16: `tests/test_early_days_return.py tests/test_early_days_platforms.py tests/test_smart_reminder_messages.py`: 123 passed; the seven moment suites of the CI step: 236 passed.
  - `tests/e2e/test_early_days_web.py`: 82 passed in Chromium and 82 in WebKit, the first in a clean environment with only `pytest` and `playwright`, as in CI. The first CI run had failed there because the test imported the server; it now reads the lesson file.
  - `tests/test_early_days_return.py` takes two minutes on PostgreSQL. In the job `native-postgres`, which has ten minutes in all, every test passed and the job was still cancelled at its limit; the suite is now a step of its own in the required `analytics-integrity`, and `native-postgres` is as on `main`. The browser suite went from `quests-ui`, which comes close to its limit on a slow runner, to `stories-ui`, for both engines; in the pull request that joins this stage with `course-path-steps` both new browser suites have a job of their own, `course-home-ui`.
  - The box stays open here: a commit cannot hold the result of its own CI run. That result is in the pull request.
  - `./gradlew testPlayDebugUnitTest testDirectDebugUnitTest lintPlayDebug lintDirectDebug`: 1237 and 1326 tests, 0 failed, lint passes.

## Stage B

### 5. R4 — the promise for tomorrow

- [ ] 5.1 The offer, the stored promise and the payment in `course_double_xp.py` and `course_gamification_service.py`; `pledge_reward` in every list that separates bonuses from study.
- [ ] 5.2 Web and Android: the question, its place at the lesson's end, one line about tomorrow, the kept promise in the next result.
- [ ] 5.3 Tests: every scenario of the spec, two awards at once on PostgreSQL, Free with no lessons left, a changed time zone, the switch closed after a promise.

### 6. R5 — before leaving (Android)

- [ ] 6.1 The flag in `home_presence`; the shortcut beside `LauncherIcons`.
- [ ] 6.2 The screen and its rows; the list of folders that may be cleared.
- [ ] 6.3 Tests: icon change, language change, signing out, the switch closed, nothing of the learner's deleted, offline.

### 7. Finish stage B

- [ ] 7.1 The same as 4.1 to 4.3 for stage B.

## Acceptance, not the building agent's work

- [ ] 8.1 Independent review and local run of each stage.
- [ ] 8.2 Owner: the pictures and a look on a real phone, his account first.
- [ ] 8.3 A Tajik speaker reads the new lines.
- [ ] 8.4 Android release that carries the screens.
- [ ] 8.5 Fourteen days after opening: how many who left the first lesson finished it later, and the return on the next day for days 1 to 4, against the fourteen days before.
