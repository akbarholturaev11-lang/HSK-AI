## ADDED Requirements

### Requirement: A learner can promise minutes a day for the new year

While the switch is open and the learner's local day is between 27 December and 31 January, the course home SHALL offer the moment `year_goal` to a learner with at least one finished lesson. The year SHALL be the coming one in December and the current one in January, and every client SHALL take it from the server's key.

#### Scenario: A promise

- **WHEN** the learner chooses 10 minutes and presses the main button
- **THEN** the existing daily minutes become 10 in the same request, the card with the promise is shown, and the question never comes again for that year

#### Scenario: Later

- **WHEN** the learner presses «Keyinroq»
- **THEN** the question comes once more, three local days later at the earliest, and then never again for that year

#### Scenario: Outside the window

- **WHEN** the learner's local day is 26 December or 1 February
- **THEN** nothing is offered

#### Scenario: The save fails

- **WHEN** the request does not reach the server
- **THEN** the screen stays, says that nothing was saved, and the promise is not shown as made

### Requirement: The question waits for its turn

The question SHALL come after every other moment of the course home, the year in review and the recap included, SHALL NOT come on the learner's first study day, and SHALL NOT open over another window. A daily XP goal that the learner set by hand SHALL stay.

#### Scenario: The year in review is due

- **WHEN** the year in review has not been opened yet
- **THEN** it opens first and the question waits for another opening of the course
