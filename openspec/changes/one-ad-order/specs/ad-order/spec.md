# Spec Delta

## Purpose

Which commercial offer a learner sees, at which moment, and when nothing is shown.

## ADDED Requirements

### Requirement: The Shop goes before an ordinary ad

At the end of a lesson the server SHALL offer at most one thing: a suitable Shop product, else an ordinary ad, else nothing. In the centre of the screen it SHALL offer only an ordinary ad or nothing.

#### Scenario: Both are possible

- **WHEN** a lesson ends, a Shop product suits the learner and an ordinary ad is active
- **THEN** the learner sees the Shop card and no ordinary ad at that moment

#### Scenario: The Shop has nothing

- **WHEN** the Shop is off, its catalogue is old, the country is not allowed or unknown, or no product suits
- **THEN** an ordinary ad is offered by its own rules

#### Scenario: Nothing suits

- **WHEN** neither a product nor an ad may be shown
- **THEN** the learner returns to the course with no empty window and no delay beyond today's

### Requirement: A Shop card answers a repeated difficulty

The server SHALL name a product only for a skill in which the learner has repeated unresolved mistakes on different days. It SHALL keep the pauses of the owner's policy for a new account, for the learner and for the product, on all devices together. The card SHALL never appear during an answer, a lesson or an AI conversation.

#### Scenario: A single mistake

- **WHEN** the learner's mistakes of a skill are few or all belong to one day
- **THEN** no product is offered for that skill

#### Scenario: A second phone

- **WHEN** the card was shown on one device and the learner finishes a lesson on another within the pause
- **THEN** no Shop card is offered there

#### Scenario: The country is not in the request

- **WHEN** no trusted country comes with the request
- **THEN** the phone's time zone decides by the rule of the limit window's video, and an unknown place gets no card

#### Scenario: A Pro learner

- **WHEN** the learner has Pro or an active Trial
- **THEN** no Shop card is offered

#### Scenario: An older app

- **WHEN** a client does not say that it can show the card
- **THEN** it receives an ordinary ad or nothing, and no Shop view is counted

### Requirement: Every product has its own screen

A Shop card SHALL be a full window made for that one product. It SHALL show, from top to bottom: the learner's own repeated difficulty and the way out in the learner's language; the product at work on that difficulty; the Shop's photo, name and price with a button to its seller, a button to free practice while today's practice is open, and «Later», which closes at once. No other button SHALL close it.

#### Scenario: Two learners, one product

- **WHEN** two learners repeat different characters and the same product suits both
- **THEN** each sees their own character on that product's screen

#### Scenario: The process moves

- **WHEN** the screen opens
- **THEN** a short movement shows the learner's own mistake being solved with the product, once, and rests on the solved state; the words, the price and the buttons stand still and can be used from the first moment

#### Scenario: Reduced motion

- **WHEN** the phone asks for reduced motion
- **THEN** the solved state is shown at once, without movement

#### Scenario: A product without its screen

- **WHEN** a product has no screen of its own, no photo, no price or no text in the learner's language
- **THEN** it is not offered

#### Scenario: Free practice

- **WHEN** the learner chooses free practice
- **THEN** practice of the same difficulty opens and nothing is bought

#### Scenario: Today's practice is over

- **WHEN** the free practice of the day is used
- **THEN** only the seller's button and «Later» are there

#### Scenario: A new product after the app was installed

- **WHEN** a product with a screen of a known format is added on the server
- **THEN** an installed app draws it without a new release, and one of a newer format is skipped

#### Scenario: The second showing

- **WHEN** the pictures of a screen or an ad's film were loaded once
- **THEN** the phone uses its own copy and the server only says whether and what to show

### Requirement: A product opens at its own seller

Every button that leads to a product SHALL open the product's page at the seller of that offer, LakLak or the Shop, and SHALL name that place in the learner's language. This holds for the advice screen and for the video that gives a lesson back.

#### Scenario: Goods of LakLak

- **WHEN** the offer is LakLak's
- **THEN** the button opens the product's own page at laklak.tj, not a page of the Shop

#### Scenario: Goods of the Shop

- **WHEN** the offer is the Shop's own
- **THEN** the button opens the product's page in the Shop

#### Scenario: The address belongs to somebody else

- **WHEN** an offer carries an address that is not its seller's product page
- **THEN** no advice screen is shown for it, and the video is shown without a button

### Requirement: The phone asks no more often than it has to

The server SHALL name the moment before which a place has nothing to show, and a client SHALL not ask for that place again before it, for at most 26 hours.

#### Scenario: Nothing today

- **WHEN** the day's number of a place is used
- **THEN** later openings of that day send no request for the place

#### Scenario: A failed request

- **WHEN** the request fails
- **THEN** the next opening asks again

### Requirement: One daily number for a place

A Shop card and an ordinary ad SHALL count towards the same daily number of the place, in the learner's own day and on all devices together.

#### Scenario: The number is used by the Shop

- **WHEN** the place allows one offer a day and the Shop card was shown today
- **THEN** the next lesson ends with no offer

### Requirement: Ordinary ads take turns

Among the ads allowed for a place, language and platform the server SHALL prefer the one this learner has seen least in the last 30 days.

#### Scenario: Three ads in the centre

- **WHEN** three ads are active and the learner opens the app three times within the daily number
- **THEN** three different ads are shown

#### Scenario: Two devices at once

- **WHEN** an ad is shown on one device while another device reports its own view
- **THEN** both views are counted

### Requirement: An ad stays on its platforms

An ad with chosen platforms SHALL be listed, shown and counted only on them, Android included.

#### Scenario: An ad for iPhone

- **WHEN** an ad is meant for the iPhone app only
- **THEN** neither Android nor Telegram receives it

### Requirement: Ordinary ads may wait for the first limit

The owner SHALL be able to choose for each place that ordinary ads begin only after the learner has reached a free limit once. Settings stored before this choice SHALL behave as they did.

#### Scenario: A new learner

- **WHEN** the choice is on and the learner has never reached a limit
- **THEN** no ordinary ad is shown on any platform

#### Scenario: The very first lesson

- **WHEN** the learner finishes the very first lesson
- **THEN** no offer follows it, whatever the settings

### Requirement: An ad shows only itself

In both places an ad SHALL fill the window. On it SHALL stand only a ring that fills until the ad may be closed and then becomes the cross, a sound button for a video, and a button that opens the external address when the admin set one. The end of a lesson MAY add the Pro button.

#### Scenario: An ad with a link

- **WHEN** the admin set an address
- **THEN** one button with the ad's own words opens it outside the course, and the ad stays until the learner closes it

#### Scenario: An ad without a link

- **WHEN** no address is set
- **THEN** there is no such button

#### Scenario: A video or picture of any shape

- **WHEN** the admin uploads a wide, square, phone-shaped or longer video or picture
- **THEN** it is accepted and shown whole on every phone: nothing is cut off its sides, top, bottom or end

#### Scenario: Seconds that were not seen

- **WHEN** the learner is at the ad's address or in another app
- **THEN** those seconds are not counted as watched

#### Scenario: The picture does not load

- **WHEN** the picture cannot be loaded
- **THEN** no window opens and no view is counted

### Requirement: Learning windows go first

An offer SHALL not open over another window, and SHALL not close one.

#### Scenario: A celebration is open

- **WHEN** a streak, year goal, recap, reminder, new-section or Pro notice window is open or due
- **THEN** the offer waits until the course screen is free again

#### Scenario: The course arrives before the ad script

- **WHEN** the course is drawn while the page is still loading its scripts
- **THEN** the ad is shown later in the same opening, not lost

#### Scenario: The network is slow

- **WHEN** the answer does not come in time or is an error
- **THEN** nothing is shown and the learner's action continues
