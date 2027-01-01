# Design

Audited on `main` `5143af04` by reading the code. Mock approved by the owner in chat on 2026-12-27.

## Decisions

### 1. The server says what stands where; nothing is stored

`app/services/course_path_steps.py` adds `path_steps` to the course map: a list of `{after, kind, state}`. `after` is the number of the lesson part it stands behind. The clients only draw it.

| Step | Where in a lesson | Done by |
|---|---|---|
| exercise: `recognition`, `pronunciation`, `mistakes` in turn | after its second part | a finished exercise: `mistake_review` (or `training`) in `course_xp_events`; recognition and pronunciation give no XP, see below |
| `story` | before the review part | a video watched to its end (`story_part_progress`) |
| `voice` | after the review of every third lesson | a call (`course_xp_events`: `voice`) |

An exercise is done by any of the three tools, because the learner may choose another one. Without an open mistake the turn of `mistakes` goes to `recognition`.

**The end of an exercise.** Recognition and pronunciation never wrote a `training` row: they give no XP, so nothing in the server told that one was done, and the task of the day's plan that opens them could not be finished either (found in the review of 2026-12-27; the first tests had written the row by hand). The report both already send at their end now says `finished`, and the server keeps one internal row for it, `practice_drill_finished` in `course_miniapp_events`, when at least three words of that exercise got a result in the last hour. The row is no XP, no streak and no study day; the path, the day's plan with its chests and the reminder's view of the plan read it. Leaving an exercise half-way sends its words as before and keeps no row. *Rejected:* XP for these exercises (a decision about rewards, not about a tick); the dates in `course_word_mastery` (the next exercise with the same words moves them, and a done step would lose its tick).

**State.** A step has its own time: from the moment the part before it was finished until the moment the next step of the same family was reached. What the learner did in that time, on the path or on the tab, is the step's.

- `done`: something was done in its time.
- `open`: reached, not done, and the last one of its family.
- `next`: not reached yet.
- A step that was passed without doing it is left out: the path does not collect debts.

So a step ticks itself wherever the work was done, and it never asks to be marked. *Rejected:* a mark sent by the client (three clients, a new write, and a tick without the work); steps that must be done before the next lesson (the course would lose lessons).

A part passed by a skip test has no XP row and so no time. Its step counts from the last known time before it.

### 2. A video step opens Lenta, not a fixed part

Lenta already chooses the next part for this learner and opens parts in order. A fixed part on a step could not open before the earlier ones. The step therefore opens Lenta as the tab does, and its label is «Lenta». Only as many steps are shown ahead as there are videos left to watch.

### 3. Daily plan

A new task `story`. It takes an empty place of the plan, or one that another exercise would get, so the plan never grows past the size of the learner's day: every third day in a plan with one free place, every second day in a longer one. It is given only when Lenta is open for the learner, a video of the level is left and today's limit is not used up. It is done when a video was watched to its end today. Quests need nothing new: they count the tasks of the plan.

**A client that does not know the task** would draw an empty circle and a button that does nothing. So the task and `path_steps` go only to a client that says it knows them: the web page always, Android with `steps=1` in the request of the map. For the others the task is left out of the answer.

### 4. Cost

Closed: no query. Open: three indexed reads, a fourth while a reached exercise step has no XP row, of one learner's rows on the map (when the parts before the steps were finished; one row that says which steps have an exercise or a call in their time; the finished videos) and the entitlement check of the video limit only when the plan has, or could get, the task.

### 5. Look

A step is smaller than a lesson and has the shape of a rounded square, so a lesson stays the main thing on the path. Its colour is the one of its tool in Trenirovka; the video is dark like the player. All words exist already in the catalogs (`nav.stories` and the short names of the plan). The first open step carries «Yangi».

Trenirovka, variant B: the call 112 px high, the dictionary and the test as two small cards, the three exercises as rows of 58 px, all on the card colour with a thin line; the drawings stay and are the only colour.

## Analytics Impact

`practice_section_opened` gets one more entry, `path`, for an opening from a step. No new event and no new metric.

## Monitoring Impact

No new route and no failure code. A failure of the steps leaves the map without them and is reported as `course_map` does for its other extras; it never costs the map.

## Risks

- **Less lesson time.** Compare lesson parts per active learner before and after, as for Lenta; stop when it is 10 % lower.
- **A longer path.** At most two and a third more steps in a lesson of four to ten parts.
