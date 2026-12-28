# Proposal

## Why

The owner approved a split in which agents do the routine Shop work and the
owner keeps only product choice and money. The connected agents can prepare but
not finish, the Shop half of the Admin PWA shows four read-only lists, and
ordinary use keeps throwing the owner back to HSK AI. On 2026-12-28 the owner
asked for one plan that covers all of it: "HSK AI and HSK AI SHOP must be equal,
each showing its own screens; the Shop's full management did not arrive".

## Evidence (2026-12-28)

Measured on HSK AI `main` bb9063532 and Shop `main` 3b79eff, both sides real,
throwaway key, empty database.

- **Jumping back.** While in the Shop, five ordinary events open HSK AI: coming
  back from the background, reopening or updating the app, a short loss of
  internet, the settings gear, and «Тавсия сиёсати» in Demand. The bell shows the
  HSK AI inbox. Cause: `clearPrivate()` resets the workspace on every lock.
- **Management.** The Shop's own admin has 24 sections and 124 owner endpoints
  (57 reads, 67 writes). The panel uses four reads and no write. Through the
  panel's bridge the Shop answers 46 reads; it refuses 11 reads and 24 writes at
  the door, and further checks accept only a direct Shop sign-in (quote draft,
  decision and issue, bank confirmation, receiving accounts, alerts, uploads).
- **Agents.** The connector has 28 tools with the rights `catalog.prepare` and
  `jobs.run`. A listing cannot go live without TJ/RU descriptions, a price, an
  approved photo and publication, and none of these four can be done through it.
  Publication exists as `catalog_publish_offer` and is hidden from connectors
  that sign in through the browser. Orders, quotes, tracking and social posts
  have no agent right at all.
- **Without a chat.** The scheduled turn handles only customer notices, account
  deletion and the catalog snapshot. Source checks and reports start by hand.

## What Changes

- The panel keeps the chosen business and place through lock, reload, update and
  loss of connection. Settings, bell and search belong to the open business.
- The Shop workspace gets its own overview and every section of the Shop's
  admin, first with what the bridge already allows, then with the actions the
  Shop refuses today, each confirmed with the owner's passkey.
- Agents may write listing texts, have the server calculate prices, confirm
  photos within a rule, publish what passes the server's checks, prepare quotes
  and purchases, and later post to approved channels.
- Due checks, reports and alerts run on schedule without an open chat.
- One misspelled setting name no longer stops the store, and a value the panel
  does not know is shown instead of vanishing.
- **Replaces** the "four lean Shop sections, no order management" limit of
  D27/S41 in `unified-admin-control-center`. Four sections stay as the main
  tabs (Shop S11.01a); the rest open from them.

## Out of scope

- Any money movement, supplier purchase, refund approval, rights or limit change
  by an agent. These stay with the owner.
- A second sign-in, a second admin app, a shared database, a new server or a
  paid model API.
- HSK AI's own MCP: read-only statistics by decision, switched off today.
- Turning on the China channel, customer sign-in or payments in the Shop.

## Capabilities

### New Capabilities
- `shop-workspace`: the Shop half of the Admin PWA: staying in the chosen business, its own sections, reads, signed actions and honest states.
- `shop-agent-delegation`: what agents and the schedule finish on their own, under which server checks, and what stays with the owner.

### Modified Capabilities

## Impact

- **HSK-AI-Bot:** `app/static/admin-pwa/{app.js,styles.css}`, `localization/ui/uz/miniapp.json`,
  `app/admin_api/pwa_shop_bridge.py`, `tests/e2e/admin_pwa_shop_browser.py`.
  No migration expected.
- **HSK-AI-SHOP:** `backend/src/{adapters,auth,routes,quotes,payments,logistics,media,pricing,reports}`,
  `shared/src/agent-tools.ts`, its PLAN and decision register. Its own branch,
  review, migrations and release. Another agent works there: agree on files first.
- **Risks:** publishing a wrong price, widening a remote agent's rights, moving
  money actions to a second sign-in path. Each is bounded in `design.md`.
- **Rollback:** see `design.md`; the bridge itself closes with
  `ADMIN_PWA_SHOP_BRIDGE_ENABLED=false`.

## Sources

- HSK AI: `docs/admin-pwa/UNIFIED_ADMIN_CONTROL_CENTER_PLANNING.md` (D27, S41,
  §16.8.13, §16.8.25), `docs/admin-pwa/BROWSER_UI_CONTRACT.md`.
- Shop `PLAN.md`: S01.04, S01.06, S06.02a–S06.07b, S07.03a, S07.04a, S09.01a,
  S11.01a–S11.06a, S12.02a, S13.02b, S15.02a/b, S16.02a; decision register,
  «one admin panel» 2026-12-18; `openspec/changes/shop-mcp-owner-oauth`.
