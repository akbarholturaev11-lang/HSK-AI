## ADDED Requirements

### Requirement: A learner who left the first lesson gets a reminder about it

While the switch is open for the learner, Smart SHALL choose a text of the kind `unfinished` for a learner who started a lesson or Starter 0 and has never earned any XP, during seven local days after the last start. The hour, the consent, the channel and the limit of one study reminder a local day SHALL NOT change, and no other sender SHALL send it. The text SHALL NOT say how much of the lesson is left.

#### Scenario: The evening after a left lesson

- **WHEN** a learner opened the first lesson today, left it, and Smart's ordinary time comes
- **THEN** one reminder is sent and its stored key begins with `unfinished.`

#### Scenario: The eighth day

- **WHEN** eight local days have passed since the last start and nothing was finished
- **THEN** the ordinary kinds are used again

#### Scenario: Starter 0 left on Android

- **WHEN** a beginner opened Starter 0 in the Android app, an already released version included, and left it
- **THEN** the server knows the start, and the reminder and the question treat it like a left lesson

#### Scenario: A learner who never opened a lesson

- **WHEN** the account finished onboarding and has no start
- **THEN** the text is the ordinary one

#### Scenario: Reminders turned off

- **WHEN** the learner turned study reminders off
- **THEN** nothing is sent

### Requirement: The return after a left first lesson asks one question

While the switch is open, the course home SHALL offer the moment `first_lesson` to such a learner when the last start is at least 30 minutes old by the server's clock, at most once a local day and three times in all. The question SHALL stand before Starter 0 opens by itself. It SHALL NOT be shown when the app was opened for a named lesson, a reminder, a link or a friend's code, nor over another window.

#### Scenario: Going on

- **WHEN** the learner chooses «Davom etaman»
- **THEN** the same lesson or Starter 0 opens at the place kept on that phone, or at its beginning when no place is kept

#### Scenario: Right after leaving

- **WHEN** the learner closes the lesson and is on the course home 10 minutes later
- **THEN** no question is shown

#### Scenario: Opened twice on one day

- **WHEN** the learner opens the first lesson in the morning and again in the evening on Android, and leaves it
- **THEN** the 30 minutes are counted from the evening

#### Scenario: The first lesson is finished

- **WHEN** any study has given XP
- **THEN** the question never comes again on any client

#### Scenario: Two phones

- **WHEN** the question was shown on one client today
- **THEN** another client of the same account does not show it today

### Requirement: Every row of the question works

The server SHALL send only the rows this learner can use, and SHALL decide levels and access with the existing course track rules. A change of level from this question SHALL be refused when the account has any XP by then.

#### Scenario: The lowest place

- **WHEN** the learner left Starter 0
- **THEN** there is no easier row

#### Scenario: A closed level

- **WHEN** the next level of the learner's track is not open for them
- **THEN** it is not offered

#### Scenario: A stale screen

- **WHEN** a second phone still shows the question after a lesson was finished on the first one, and the learner chooses an easier level there
- **THEN** the level and the progress stay as they are and the course opens

### Requirement: With the switch closed nothing changes

With the switch closed, the course map, the reminders and the number of database statements SHALL be what they were before this change.

#### Scenario: An ordinary learner with the switch open

- **WHEN** a learner with XP loads the course map
- **THEN** no additional database statement runs
