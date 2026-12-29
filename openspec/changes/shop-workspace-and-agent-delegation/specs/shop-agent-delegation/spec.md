# Spec Delta

## Purpose
Defines which Shop work agents and the schedule finish without the owner, which checks the server makes instead of the owner, and which decisions no agent can make.

## ADDED Requirements

### Requirement: Routine catalog work needs no owner
After the owner gives a photo, a link and a channel, a connected agent with the routine-work right SHALL be able to bring the product to the website without another owner action, if every server check passes.

#### Scenario: Complete product
- **WHEN** the texts, price, photo, source and stock pass the server's checks
- **THEN** the agent publishes the listing and the owner receives one notice with the price, margin and a way to remove it

#### Scenario: Something is missing
- **WHEN** a check fails
- **THEN** the listing stays private, the agent gets the exact reasons, and the owner is asked only for what no agent can supply

### Requirement: Listing texts
An agent SHALL be able to write and correct the TJ and RU title, description, category and tags of a product. Prohibited goods and unsupported claims MUST be refused by the server.

#### Scenario: Correcting a published text
- **WHEN** an agent corrects the text of a published listing
- **THEN** the previous text stays in the history and can be restored

### Requirement: Prices are calculated by the server
A China price SHALL be calculated by the server from a fresh verified cost, exchange rate, freight, fees and the owner's margin rule. An agent MUST NOT be able to type that price. A LakLak price and stock SHALL be recorded only as seen on the listing, with a new screenshot.

#### Scenario: Margin below the minimum
- **WHEN** the calculated contribution margin is below the owner's minimum
- **THEN** no price is saved and the listing cannot be published

#### Scenario: Missing or old input
- **WHEN** the cost, rate or freight is missing or no longer fresh
- **THEN** the price stays unknown and is not estimated

#### Scenario: LakLak listing changed
- **WHEN** the listing shows another price or no stock
- **THEN** the new fact is saved with its screenshot and the website follows it

### Requirement: Photo approval by rule
An agent SHALL put up a photo of the exact item itself, whether the owner supplied it or it comes from the seller's page (owner, 2026-12-29). The record MUST keep the origin the agent named, the picture MUST be a square WebP, and an agent MUST NOT approve a photo the owner blocked or change its recorded origin.

#### Scenario: Photo from the seller's page
- **WHEN** the only photo comes from the seller's page
- **THEN** the product goes live without the owner, the record says where the photo came from, and the owner's notice of the publication offers removal.

### Requirement: Orders are prepared, not decided
An agent with the routine-work right SHALL be able to read what was ordered and prepare a quote, a purchase task and a tracking update. It MUST NOT see the customer's name, phone, address or payment proof, and MUST NOT send a quote, confirm money, buy or refund.

#### Scenario: Custom request
- **WHEN** a customer asks for an item
- **THEN** the agent attaches a verified source and a calculated quote, and the owner only accepts or rejects it

#### Scenario: Forbidden step
- **WHEN** an agent calls a money, refund, rights or limit action
- **THEN** the server refuses it whatever the agent was told

### Requirement: Social posts
Posting SHALL stay off until the owner names the Shop's Instagram and Telegram accounts. After that an agent SHALL post only for a published listing whose price and stock are checked again just before posting.

#### Scenario: Stock ran out before the post
- **WHEN** the item is out of stock at posting time
- **THEN** the post is held and no channel is told it is available

### Requirement: One right, granted once
Routine work SHALL be one right that reaches an agent only through a new approval naming in Uzbek everything it covers. An existing connection MUST NOT gain them by itself. The owner SHALL be able to pause all agents at once and end one connection.

#### Scenario: Existing connection
- **WHEN** the routine-work right is introduced
- **THEN** connected agents keep only preparing until the owner approves them again

#### Scenario: Stop everything
- **WHEN** the owner pauses automation
- **THEN** no agent write succeeds, and paid orders and customer answers continue

### Requirement: The Shop runs without a chat
The Shop SHALL queue due source checks, send the owner's reports and alerts, and treat facts nobody checked in time as unknown, whether or not an agent or AI is available. A missing figure MUST be shown as unknown, not as zero.

#### Scenario: No agent is running
- **WHEN** checks are due and no agent takes them
- **THEN** each waits once in the queue, expired facts are treated as unknown, and the owner is told once

#### Scenario: Daily report
- **WHEN** the owner's report time comes
- **THEN** one message lists sales, revenue, new orders, what waits for the owner and problems

#### Scenario: Misspelled setting
- **WHEN** an optional setting is saved under a wrong name or is damaged
- **THEN** the store keeps selling, only the related feature stays closed, and the owner sees which name is not recognised
