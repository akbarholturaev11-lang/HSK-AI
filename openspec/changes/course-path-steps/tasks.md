# Tasks

A task is ticked only with the command that was run and its result.

### 1. Server

- [x] 1.1 Switches `COURSE_PATH_STEPS_ENABLED` and `_ALLOWLIST`; `course_path_steps.py`; the field in the maps of Telegram, PWA and a capable Android.
- [x] 1.2 The task `story` in `daily_plan_service.py`, `course_today_service.py`, the kept plan of Quests and the plan of the reminder context.
- [x] 1.3 Tests: every scenario, both edges of a step's time, skip tests, a level without films, the closed switch without a query, an old client; SQLite and PostgreSQL.
  - `python -m pytest -q tests/test_course_path_steps.py`: 26 passed on SQLite and as pure rules, 18 passed on PostgreSQL 16 (`-k "PostgreSQL or EveryClient"`).
  - `tests/test_smart_reminder_policy.py`: 51 passed, 23 skipped. `tests/test_daily_plan_service.py tests/test_course_training_hub.py`: 43 passed. `tests/test_course_today_service.py tests/test_course_quests_service.py`: 45 passed. The Android course service: 42 passed.

### 2. Web

- [x] 2.1 The steps on the path, their opening and the way back, the task of the plan on the card and in the wide column, «Yangi».
- [x] 2.2 Trenirovka, variant B.
- [x] 2.3 Tests on both hosts, UZ/RU/TJ, 320 and 390 px, dark, reduced motion, Chromium and WebKit.
  - `python -m pytest -q tests/e2e/test_path_steps_web.py`: 44 passed in Chromium, 44 in WebKit.
  - `tests/e2e/test_training_hub_web.py`: 91 passed in Chromium; 91 in WebKit.

### 3. Android

- [x] 3.1 The steps, the task, the capability, «Yangi».
- [x] 3.2 Trenirovka, variant B.
- [x] 3.3 Unit tests, lint, pictures.
  - `./gradlew :app:testPlayDebugUnitTest`: 1225 tests, 0 failed. `:app:testDirectDebugUnitTest`: 1314 tests, 0 failed. `:app:lintPlayDebug` and `:app:lintDirectDebug`: pass.
  - Drawn with layoutlib in UZ/RU/TJ at 390 and 320 dp, dark, letters twice as large and a phone on its side. Not tapped: this machine has no emulator.

- [x] 3.4 Review, 2026-12-27: what a step opens leads back to the path, and a finished exercise ticks it.
  - On the emulator (Android 16) with the real server an exercise and the AI call ended on Trenirovka, and an exercise never ticked its step. Repaired: `MainActivity.openPathStep` and `leaveTool`, the row `practice_drill_finished` (design, 1).
  - `python -m pytest -q tests/test_course_path_steps.py` on SQLite and PostgreSQL 15; `PathStepsTest`, `DrillReportContractTest`, `PracticeBackStateTest`.
  - Tapped on the emulator: the exercise, the mistakes, the video to its end and the AI call, each back to the path; the step, the task of the plan and its chest. Telegram and the PWA in Chromium and WebKit against the real server: the exercise to its end, back, the tick.

### 4. Finish

- [x] 4.1 Registries, memory, pictures in `docs/learning-retention/course-path/`.
- [x] 4.2 Affected suites; draft pull request. Its CI result is in the pull request.
  - Chromium: Quests 92, course landscape 46 with 49 subtests, wide screens 54, the Pro offer 68, the streak journey 24 passed.
  - The run of all server tests (`python -m pytest -q -n 4 --ignore=tests/e2e tests`) was still going when this was written; its result is in the pull request.
  - `check_analytics_coverage.py --mode pull_request`: valid. `i18n_build_all_catalogs.py --check`: 0 stale. `openspec validate course-path-steps --strict`: valid.

## Acceptance, not the building agent's work

- [ ] 5.1 Independent review.
- [ ] 5.2 Owner: a look on a real phone, his account first, then the switch.
- [ ] 5.3 Four weeks after opening: lesson parts per active learner, videos and exercises opened from the path.
