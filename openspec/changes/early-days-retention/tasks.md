# Tasks

R1 to R5, owner's order of 2026-12-27. A checkbox records verified evidence only: write the command and its result under the line. Never tick a line for something that was not run.

Two stages, one draft pull request each. Stage B starts only after stage A was reviewed. Merging, opening a switch and an Android release are the owner's decisions.

## 0. Before the first line of code

- [ ] 0.1 Read `AGENTS.md`, `AI_RULES.md`, `PROJECT_MEMORY.md`, `localization/README.md`, `docs/PERFORMANCE_PWA_PROGRESSIVE_LOADING.md`, `.agents/skills/hsk-ai-ui/SKILL.md`, and `openspec/changes/` `course-streak-journey`, `course-reminder-optin`, `course-quests-hub`, `first-study-day`, `smart-reminder-sole-sender`.
- [ ] 0.2 Check every file and name of `design.md` against the current `main`. When something differs, the code is right: correct the design in the same pull request and say so.

## Stage A

### 1. R1 — the reminder

- [ ] 1.1 One renewed record of the last start for the three hosts and Starter 0, `last_lesson_start` and `first_lesson_left` in `course_lesson_start_grant.py`; the switch in `app/config.py`.
- [ ] 1.2 The kind `unfinished` in `smart_reminder_messages.py`; six texts in the canonical notification catalogs, UZ/RU/TJ, generated.
- [ ] 1.3 Migration for the situation check; model `SITUATIONS`; the Admin label and its Uzbek Cyrillic, Russian and Tajik text.
- [ ] 1.4 Tests: every scenario of the spec, the order of kinds, a retry keeps its text, Telegram, PWA and Android delivery, an Admin custom text still wins, SQLite and PostgreSQL. Migration up, down and up on PostgreSQL.

### 2. R2 — the question

- [ ] 2.1 The moment, its rows and its count in `course_moments.py` and `home_state`; `easier` and `harder` in the three `MomentAck` contracts; the optional condition of the three track switches and its refusal when XP exists.
- [ ] 2.2 Web, both hosts: the window in `course-moments.js`, before Starter 0's own opening; back, swipe and Escape close it.
- [ ] 2.3 Android: the same window in `feature/moments`, before `foundation.mustComeFirst` opens Starter 0.
- [ ] 2.4 Tests: rules at their edges, the number of statements for an ordinary learner, another account, both web hosts in Chromium and WebKit, Android unit tests; the shipped Android parser ignores the unknown kind.

### 3. R3 — the goal for the year

- [ ] 3.1 The offer, the window and the two showings on the server; the key in the three contracts.
- [ ] 3.2 Web and Android screens, the existing share, the failed save.
- [ ] 3.3 Tests: days at the edges in three time zones, December and January, a daily goal set by hand, the year in review first.

### 4. Finish stage A

- [ ] 4.1 Analytics and monitoring registries, `PROJECT_MEMORY.md`, the impact statement of the pull request.
- [ ] 4.2 Pictures of every new screen in UZ, RU and TJ at 320 and 390 px, web and Android, in `docs/learning-retention/early-days/`.
- [ ] 4.3 The affected server, web and Android suites; what fails on `main` too is named with proof. Draft pull request, required CI green. Stop and report.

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
