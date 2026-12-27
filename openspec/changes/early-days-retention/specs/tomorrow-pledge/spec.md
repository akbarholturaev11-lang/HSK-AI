## ADDED Requirements

### Requirement: The first days of a streak ask for a promise

While the switch is open, the answer to a finished lesson SHALL offer a promise for the next local day when the lesson is the first study of the day, the streak is now 2, 3 or 4 days and no freeze was used that day. A client SHALL draw it after everything else of the lesson's end and SHALL NOT draw it when the same answer asks for reminders or offers a widget.

#### Scenario: The second day

- **WHEN** a lesson brings the streak to 2 and nothing else is asked
- **THEN** the learner sees the question about tomorrow with its reward

#### Scenario: The fifth day

- **WHEN** a lesson brings the streak to 5
- **THEN** no promise is offered

#### Scenario: A second lesson on the same day

- **WHEN** the learner finishes another lesson that day
- **THEN** no promise is offered again

### Requirement: A kept promise is paid once

The first study of the promised local day SHALL add the promised XP as a separate bonus row when no freeze was used for that day. The bonus SHALL be given once, SHALL NOT be multiplied, SHALL NOT move the streak and SHALL NOT count as study. A promise already made SHALL be paid even if the switch was closed meanwhile.

#### Scenario: Practice keeps it

- **WHEN** a learner without lessons left today finishes a practice on the promised day
- **THEN** the bonus is given

#### Scenario: A freeze

- **WHEN** the learner comes a day later and a freeze covers the promised day
- **THEN** no bonus is given and nothing is said about it

#### Scenario: Two requests at once

- **WHEN** two studies of the promised day are saved at the same moment
- **THEN** one bonus row exists

### Requirement: Tomorrow's reward is told once

When tomorrow's first lesson also counts twice, the promise SHALL name both rewards in one line and the result SHALL NOT repeat the other line about tomorrow.

#### Scenario: Quests are open

- **WHEN** the promise is shown to a learner for whom tomorrow counts twice
- **THEN** one line names 2× XP and the promised XP
