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
#### Scenario: Access recheck in either Android flavor
- **WHEN** a map/trial refresh is still running
- **THEN** show that the check is still in progress, coalesce duplicate checks and never expose a purchase route in Play.
