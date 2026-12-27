# Proposal

## Why

Owner request 2026-12-27: the videos of Lenta and the exercises of Trenirovka, without the test, should stand on the course path between the lessons and in the day's tasks, as one whole; and the buttons of Trenirovka are too loud and should be smaller. Today a learner who only follows the path never meets either of them.

It needs an OpenSpec change because it changes the course path and the daily plan on three clients. It builds on `story-series-training-hub` (Lenta and Trenirovka) and `course-quests-hub` (the plan and its chests).

## What Changes

- **Path:** one exercise and one video in every lesson of the course, an AI call after every third one. They are optional: a lesson never waits for them.
- **Daily plan:** a video on some days, in one of the places the plan already has.
- **Trenirovka:** the same six entries, smaller and calm (owner's choice of 2026-12-27, variant B).
- **One switch for the path and the plan,** off by default. The look of Trenirovka has no switch of its own: the tab already has one.

**Not in this change:** the HSK test and the dictionary on the path, XP or a streak day for a video (owner's decision in `story-series-training-hub`), new limits, new content, Desktop.

**Films:** every level has them since 2026-12-27: HSK 1 gets the series of HSK 2 and HSK 4 those of HSK 3 (`story_content.fits`), on the path as in Lenta.

## Capabilities

### New Capabilities

- `course-path`: the steps between the lessons.

### Modified Capabilities

None under `openspec/specs/`. The deltas `daily-plan` and `training-hub` add requirements to capabilities that live in other active changes.

## Impact

| Client | Effect |
|---|---|
| Telegram Mini App and learner PWA | Full scope, always together |
| Android Direct and Play | Full scope in a new release. An older version sends no capability, so it gets neither the steps nor the video task |
| macOS / Windows | Frozen: same as an older Android |

**Rollback:** the switch. Nothing is stored, so nothing has to be removed; a video task kept in today's plan is left out of the answer.
