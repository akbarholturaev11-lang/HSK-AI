## ADDED Requirements

### Requirement: Exercises and videos stand between the lessons

While the switch is open the course path SHALL show, inside every lesson of the course, one exercise after its second part and one video before its review part, and an AI call after the review of every third lesson. The HSK test and the dictionary SHALL NOT stand on the path. A level without a video SHALL show no video step.

#### Scenario: A lesson of five parts on HSK 2

- **WHEN** the learner opens the path
- **THEN** an exercise stands after part 2 and a video after part 4, before the review

#### Scenario: A level without films

- **WHEN** the level has no film
- **THEN** the path shows exercises and calls and no empty place for a video

#### Scenario: The switch is closed

- **WHEN** the switch is closed, or Lenta and Trenirovka are closed for the account
- **THEN** the map has no new field, no new query runs and the path is the same as before

### Requirement: A step never holds the course

A step SHALL be optional. No lesson, limit, XP or streak SHALL depend on it, and the current lesson SHALL stay the one marked «Davom etish».

#### Scenario: Passed by

- **WHEN** the learner finishes the next parts without the step
- **THEN** the lessons open as before, and the step is gone from the path once a later one of its family is reached

### Requirement: A step ticks itself

A step SHALL be done when the learner did its work in its own time, on the path or anywhere else in the app, and SHALL stay done.

#### Scenario: Done from the tab

- **WHEN** the learner reached the exercise step and does an exercise from Trenirovka
- **THEN** the step is done at the next map

#### Scenario: The work of an earlier step

- **WHEN** a later exercise step is reached and nothing was done since that day
- **THEN** the later step is open, whatever was done for the earlier one

### Requirement: A step opens the tool the learner already has

A step SHALL open the same screen, with the same access and limit, as Trenirovka or Lenta, and SHALL lead back to the path.

#### Scenario: Today's limit is used up

- **WHEN** a Free learner taps the video step after three new videos today
- **THEN** Lenta says so in its own way, and nothing else is counted

#### Scenario: Not reached yet

- **WHEN** the learner taps a step ahead of the current lesson
- **THEN** nothing opens
