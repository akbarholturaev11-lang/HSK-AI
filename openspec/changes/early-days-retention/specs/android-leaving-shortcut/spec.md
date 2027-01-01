## ADDED Requirements

### Requirement: The icon's menu offers help before the app is deleted

While the server's switch is open for a signed-in learner, the Android app SHALL publish one shortcut on its launcher icon, in the learner's language, that opens the screen «Ketmang!». The shortcut SHALL follow a change of icon and of language and SHALL disappear after signing out or when the switch closes. No new permission and no new exported component SHALL be added.

#### Scenario: The icon has changed

- **WHEN** the home presence has put another launcher icon on the screen
- **THEN** the shortcut is on that icon

#### Scenario: The switch closes

- **WHEN** the next course map comes without `leaving_shortcut`
- **THEN** the shortcut is removed

### Requirement: The way to delete the app stays open

The screen SHALL lead to the system's page of the app in one tap, and every other row SHALL open an existing working place of the app.

#### Scenario: Deleting anyway

- **WHEN** the learner presses «Baribir o'chirish»
- **THEN** the system's page of HSK AI opens, where it can be deleted

### Requirement: Freeing space loses nothing of the learner's

«Joy yetmayapti» SHALL delete only downloaded sound and video that can be loaded again. Progress, unsent answers, the account, settings and the bundled dictionary SHALL stay.

#### Scenario: Answers wait to be sent

- **WHEN** a lesson finished offline has not been sent yet and the learner frees space
- **THEN** the lesson is still sent when the network returns
