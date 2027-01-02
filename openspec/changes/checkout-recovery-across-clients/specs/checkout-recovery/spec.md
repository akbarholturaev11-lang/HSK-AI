## ADDED Requirements

### Requirement: A late response cannot select the wrong offer or tariff
The client SHALL bind display and payment actions to the currently verified account, route and selection; a provisional price SHALL NOT enable a charge.
#### Scenario: Web client with a cold offer module
- **WHEN** the server offers Trial or prices at a locked lesson while scripts/styles are pending
- **THEN** show loading or retry, or honor Back, never a different offer.
#### Scenario: Quick Profile checkout
- **WHEN** a quiet matching profile overview arrives after tapping Pro
- **THEN** show matching available regional prices, without enabling payment, while the actual opening is recorded and authoritative prices are read.
#### Scenario: Desktop checkout state changes during a read
- **WHEN** the owner, mode, tariff or method changes before the previous response
- **THEN** ignore the old result, fetch once for the new scope, and never submit instructions for stale selection.

### Requirement: Leaving a payment wait is not cancelling a payment
The Android checkout SHALL let an owner leave an inconclusive wait after 120 seconds, return to their plans and check the existing attempt; issuance SHALL rely on its real provider/manual state.
#### Scenario: Slow, paid, failed and pending responses
- **WHEN** an invoice is unknown/processing, then confirmed paid or terminal unpaid
- **THEN** allow browsing while unknown without issuing a duplicate; preserve late success and receipts, allow a normal new start after confirmed terminal unpaid state.
#### Scenario: Owner explicitly confirms a second invoice
- **WHEN** the prior Lava invoice is still pending/unknown at least 120 seconds after creation and the owner explicitly accepts a dual-payment warning
- **THEN** recheck its authenticated status before issuing; suppress the new invoice on paid; otherwise protect a distinct successor by prior-invoice ownership, server age and idempotency. Never auto-create, mark the original failed or auto-refund. If both subscriptions become active, explicitly disclose recurring exposure and offer per-contract support rather than cancelling one arbitrary contract. Both real contracts keep dated receipt and entitlement history; repeated events for the same contract do not grant again.
#### Scenario: Restore plans after temporary catalog outage
- **WHEN** a linked reservation has failed entirely before any provider invoice POST and the catalog becomes available
- **THEN** retain the failed reservation and original linkage for audit, free its live slot, and allow a new explicitly confirmed retry under the original constraints. An uncertain or rejected provider POST must not free the slot.
#### Scenario: Restored invoice lacks its hosted URL
- **WHEN** the client recovers a pending ID but no verified payment URL
- **THEN** allow checking, browsing and support but never advertise a functioning Resume action or synthesize a payment URL.
#### Scenario: Access recheck in either Android flavor
- **WHEN** a map/trial refresh is still running
- **THEN** show that the check is still in progress, coalesce duplicate checks and never expose a purchase route in Play.

#### Scenario: Paid access coexists with a second, unresolved invoice
- **WHEN** verified paid access and an unresolved related invoice are present on reopen
- **THEN** verified management outranks waiting; status or support remains available without an ambiguous cancellation. Show the real count if two subscriptions renew. If a charge awaits activation, report that without implying all subscriptions stopped.
#### Scenario: An automatic status refresh follows a real opening
- **WHEN** the current Android checkout refreshes its overview without a new user entry
- **THEN** reuse only a recent acknowledged entry for the same account, source, mode, provider and client; a genuinely new opening receives a distinct entry.
