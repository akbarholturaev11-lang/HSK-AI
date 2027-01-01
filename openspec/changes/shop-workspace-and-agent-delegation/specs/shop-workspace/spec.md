# Spec Delta

## Purpose
Gives HSK AI SHOP the same standing as HSK AI in the one Admin PWA: the panel stays in the business the owner chose, shows that business's own sections, and carries out its owner actions with the owner's existing passkey.

## ADDED Requirements

### Requirement: The chosen business is kept
The Admin PWA SHALL keep the chosen business and its open section until the owner changes them. Only the names of the business and section may be remembered on the device; no figure, name or record of either business may be.

#### Scenario: Return from the background
- **WHEN** the owner leaves the app from a Shop section, comes back and passes Face ID
- **THEN** the same Shop section opens and reads its data again

#### Scenario: Reopened, updated or offline for a moment
- **WHEN** the app is reopened, a new version is accepted, or the connection returns
- **THEN** the panel opens in the business used last

#### Scenario: The Shop is no longer connected
- **WHEN** the remembered business is the Shop and the bridge is off
- **THEN** HSK AI opens and the switch shows the Shop as «уланмаган»

#### Scenario: A notification
- **WHEN** the owner opens a notification that belongs to one business
- **THEN** that business opens on the matching record

### Requirement: Each business has its own controls
In the Shop, the overview, main tabs, More list, search, bell and settings SHALL show Shop content. No Shop control SHALL open an HSK AI screen without naming HSK AI on the control.

#### Scenario: Settings and bell in the Shop
- **WHEN** the owner taps the gear or the bell in the Shop
- **THEN** Shop settings or Shop messages and alerts open and the Shop stays selected

#### Scenario: Learner recommendation policy
- **WHEN** the owner opens the policy that HSK AI owns from Shop Demand
- **THEN** it opens as a sheet over the Shop and closing it returns to Demand

### Requirement: Every Shop section is reachable
The Shop SHALL offer Overview, Products, Orders and Batches, Finance, and Demand as main tabs, and every other section of the Shop's admin from them. A section that cannot act yet SHALL say what is missing and offer the Shop's own admin, never an inert button.

#### Scenario: Section list
- **WHEN** the owner opens More in the Shop
- **THEN** all sections named in the parity table of `design.md` are listed

#### Scenario: A value the panel does not know
- **WHEN** the Shop sends a status, reason or count without a label
- **THEN** the panel shows the row with a neutral label instead of hiding it

### Requirement: Shop actions use the owner's existing passkey
The owner SHALL confirm every Shop action that moves money, opens receiving accounts, changes limits, publishes or removes a listing with the passkey of the Admin PWA. The confirmation MUST be bound to one action and its exact content and work once. The Shop SHALL keep its own checks, audit and pauses.

#### Scenario: Confirmed action
- **WHEN** the owner confirms a received payment in the Shop section
- **THEN** the Shop records it once, with the owner, the exact payment and the time

#### Scenario: Changed or repeated content
- **WHEN** the content differs from what was confirmed, or the same confirmation is sent again
- **THEN** the Shop refuses it and nothing changes

#### Scenario: Unknown result
- **WHEN** the answer is lost after an action was sent
- **THEN** the panel shows the action as uncertain, reads the actual state and never repeats it by itself

### Requirement: The owner's work comes first
The Shop overview SHALL start with what waits for the owner, ordered by urgency, each row in words with its order or product and one direct way to act.

#### Scenario: Payment waits
- **WHEN** a customer's receipt waits for confirmation
- **THEN** the overview and the bell show it once each, and one tap opens that receipt
