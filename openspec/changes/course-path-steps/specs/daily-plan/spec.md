## ADDED Requirements

### Requirement: A video can be one of the day's tasks

While the switch is open the daily plan SHALL give one of its places to a video every third day when it has one free place, and every second day when it has more. The plan SHALL NOT grow past the size of the learner's day and the lesson SHALL stay first. The task SHALL be done when a video was watched to its end on that local day.

#### Scenario: Watched from the tab

- **WHEN** the task is in the plan and the learner watches a video from Lenta to its end
- **THEN** the task is done and counts for the day's chests like any other

#### Scenario: Nothing to give

- **WHEN** no video of the level is left, today's limit is used up, or Lenta is closed for the account
- **THEN** the plan is built as before

### Requirement: Only a client that knows the task gets it

The server SHALL leave the video task and the steps out of the answer to a client that did not say it knows them.

#### Scenario: An older Android

- **WHEN** an app that does not send the capability reads a plan that holds the video task
- **THEN** the task is left out and the plan is complete without it
