# Task for the building agent

The owner starts this work himself. Build only the stage he names; when he names none, build **stage A** and stop.

- **Stage A:** groups 0 to 4 of `tasks.md`: R1 the reminder, R2 the question on the return, R3 the goal for the year.
- **Stage B:** groups 5 to 7: R4 the promise for tomorrow, R5 the Android screen before leaving. Only after stage A was reviewed.

Read `proposal.md`, `design.md`, every `specs/*/spec.md` and `tasks.md` in this folder first. The scenarios of the specs are the acceptance criteria.

## Branch

Work on a branch made from `planning/early-days-retention-20261227`, with the current `main` merged into it. The plan's commits stay in the pull request.

## Rules that decide whether the work is accepted

1. Read the files of task 0.1 before coding. Reuse what exists. A new service, module, API route, table, scheduler or algorithm is allowed only after showing that nothing existing can carry it.
2. Check every name in `design.md` against the code. When they differ, the code is right: correct the design in the same pull request and name the difference in its text.
3. Every part has its own switch, closed by default, with an allowlist. With the switch closed, behaviour and the number of SQL statements are the same as on `main`; a test proves it.
4. Do not change prices, Pro and Trial rights, the free lesson limits, lesson content, results, streak or XP rules (except the bonus of R4), onboarding, Practice, the bottom menu, ads or existing copy.
5. One additive migration, for R1. Take the next free number after the real head and check it again before finishing, because other branches are being merged. Rehearse up, down and up on PostgreSQL.
6. New copy goes through the canonical catalogs in `localization/`, in Uzbek, Russian and Tajik together, and is then generated. Never edit a generated file by hand. Keep it very short and do not repeat in words what the screen shows.
7. Screens follow `.agents/skills/hsk-ai-ui/SKILL.md` and the existing moments: the canonical Panda, our colours, one main button. No new picture, sound or animation files, and nothing of another company's app: no art, copy, audio or code.
8. `app/static/course-v3.html` has guards that depend on line positions and on the `?v=` tokens of shared scripts. Put new code into `app/static/course_v3_data/course-moments.js` where possible, leave the page's existing lines in their places, and re-anchor the asset, i18n, monitoring and analytics guards honestly when a token changes. Never loosen a guard, delete a test or skip one.
9. A changed Kotlin file of the Android app needs a changed `*Test.kt`. An older client ignores the new moments; test it.
10. This repository is public. No usage or production numbers, user IDs, names, e-mail addresses or secrets in code, tests, commits or the pull request.
11. Never commit `graphify-out/`. No force-push, no rewritten history, no `--no-verify`. Leave other branches and pull requests alone.
12. Do not merge, open a switch, touch production or release Android.

## Tests

The affected Python suites on SQLite and PostgreSQL; the browser tests on both web hosts in Chromium, and in WebKit where it is available; the Android unit tests and lint where the SDK is available; the i18n, analytics-coverage and monitoring guards; `openspec validate early-days-retention --strict`.

What cannot run in your environment is named and left to CI. A failing test is checked on `main` too and named with proof. A line of `tasks.md` is ticked only with the command and its result under it. Never write that something works on a real phone.

## Done

- One draft pull request to `main` for the stage, small readable commits, required CI green.
- Its text: what changed for each part, the affected-client matrix, switches and rollback, the migration, differences from the design, what was run with results, what was not verified.
- Small pictures of every new screen in UZ, RU and TJ at 320 and 390 px, web and Android, in `docs/learning-retention/early-days/`.
- Then stop. An independent reviewer checks the pull request; answer the findings with fixes on the same branch.
