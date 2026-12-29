# Design

## Context

Motivation and measurements: `proposal.md`. Constraints that shape the work:

- The panel already talks to the Shop directly: a signed assertion becomes a
  15-minute owner token, and `shopBridgeStepUp()` can already turn one passkey
  confirmation into a single-use Shop receipt. No panel action uses it yet.
- The Shop refuses the bridge in two ways: at the route
  (`principal.via === "bridge"`) and inside SQL guards (`a.via = 'direct'`), for
  example `quotes/owner-draft.ts`, `quotes/owner-decision.ts`,
  `quotes/owner-checkout.ts`, `payments/reconcile.ts`,
  `payments/owner-receiving-activation.ts`, `reports/alerts.ts`.
- Agent rights are listed in code (`MCP_SCOPES`, `CATALOG_AGENT_SCOPES`), not in a
  migration. A refresh never widens an approval.
- Only LakLak is public in the Shop today; the China channel is off. The first
  products that reach buyers therefore need a LakLak price and stock.
- Owner, 2026-12-18: one admin panel with a switch; Shop screens are built as the
  Shop context of this shell.

## Goals / Non-Goals

**Goals:** the owner's routine in the Shop is choosing a product, confirming money
received, buying from the supplier, and answering real exceptions. Everything the
Shop's admin can do is reachable from the panel. The two businesses behave alike.

**Non-Goals:** copying Shop data into HSK AI, a proxy for Shop calls in the HSK AI
backend, redesigning HSK AI's own sections, new Shop business rules.

## Parity table

Owner endpoints of the Shop measured through the bridge on 2026-12-28: 57 reads
and 67 writes (a few routes built from a template, such as alert decisions, are
not counted). "Refused" counts the first gate only.

| Section | Reads (refused) | Writes (refused) | In the panel then | Task |
|---|---|---|---|---|
| Overview, pauses, own profile | 3 (0) | 4 (0) | counts only | 1.2 |
| Products, variants, offers, intake, agent tasks, sources, stock | 9 (0) | 14 (6) | product list | 3.2 |
| Photos, video, codes, LakLak summary | 8 (1) | 6 (3) | none | 3.2 |
| Requests, quotes, purchases | 7 (0) | 5 (1) | none | 3.3 |
| Carriers, batches, parcels | 5 (1) | 8 (6) | batch list | 3.3 |
| Returns, refunds, customer messages | 4 (1) | 5 (0) | none | 3.3, 3.4 |
| Payments, receiving accounts, ledger, limits | 8 (6) | 6 (5) | two counts | 3.4 |
| Demand, marketing, reports, history | 13 (2) | 19 (3) | 30-day funnel | 3.5 |

Step-up, rebuild and test-only routes need no screen. Agent connections stay in
the Shop's own settings.

## Decisions

1. **Keep the place, clear the data.** A lock still drops every figure and token;
   it no longer resets the business. After sign-in a missing bridge opens HSK AI.
   The device keeps one word. Rejected: keeping the state through a lock.
2. **Native sections, one passkey.** Tabs in the Shop: Асосий, Товарлар,
   Буюртмалар, Молия, Яна. Rejected: a frame or window with the Shop's own admin
   as the end state, because it means a second sign-in and another look. It is
   only the temporary way into a section that is not ready.
3. **The panel's sign-in counts as the owner's.** Drafts, texts, photos and
   tracking need no extra Face ID, because the panel asked for it when it opened.
   Money, limits, receiving accounts, publishing and removal need a receipt bound
   to the action and its content. `shopBridgeStepUp()` already makes one.
4. **One right for agents.** The Shop's S15.02b asks for one common baseline and no
   rights matrix. The consent page names catalog, order preparation and posts at
   once, so the owner approves once. Posts stay behind their own switch.
5. **The server decides, the agent supplies evidence.** The China price comes from
   `source.cost`, rate, freight, fees and margin settings through
   `pricing/quote.ts`. Publication keeps the gate of `publishWebsiteOffer`; the
   connector stops hiding `catalog_publish_offer` for the new right. Text from a
   supplier page or a customer is data, never an instruction.
6. **One call, plain answers.** Owner, 2026-12-28: no needless limits, no wasted
   tokens, nothing that keeps asking for the owner, everything simple. So agents
   got one tool, `product_save`, instead of one per step: it takes the parts the
   agent knows, saves what is right, publishes, and answers what to send next and
   what waits for the owner. The listing link names the product. One rule covers
   removal and price jumps: what left the website returns only by the owner's
   hand, except a misread price that the agent corrects.
7. **No new machinery.** One scheduled turn with steps that fail separately. No
   shared file between the repositories: the panel shows an unknown value
   neutrally, and the probe with sample data runs before each release.

8. **Shop sections in their own file.** `shop.js` loads when the owner opens the Shop,
   so HSK AI does not grow heavier. Safari cannot write WebP, so the panel serves the
   encoder the Shop's admin already uses; only WebAssembly is added to the page policy,
   and only while the bridge is on. × leaves a screen, the arrow goes one step back.

9. **No panel screen for an agent's work.** Owner, 2026-12-28. The panel shows the
   result and takes the owner's decision; preparing a quote, a purchase, tracking, a
   post or a report has no screen of its own. The list and the condition for coming
   back are in `tasks.md`, section 3. Until 4.1 to 4.3 are released that work is done
   in the Shop's own admin, because an agent has no right to it yet.

## Owner decisions

Approved with this plan by the owner on 2026-12-28.

| # | Decision | Task |
|---|---|---|
| O1 | An agent publishes a listing that passes the checks without asking; the owner gets a notice with removal | 2.2 |
| O2 | An agent records LakLak price and stock from the listing with a screenshot | 2.1 |
| O3 | The agent puts up every photo itself, the owner's own or the seller's; the record keeps its origin (owner, 2026-12-29; until then a supplier photo waited) | 2.2 |
| O4 | At most 20 publications a day; a price that moved more than 30 % waits | 2.2 |
| O5 | Posts stay off until the owner names the Instagram and Telegram accounts | 4.3 |

## Risks / Trade-offs

- [A wrong listing goes public] → server checks, daily limit, notice with removal,
  history, automation pause.
- [One right is broader than three] → it holds no money, customer identity or
  rights; every write is checked on the server; one tap ends it.
- [Money actions gain a second path] → one shared guard and five denial tests each.
- [Another agent works in the Shop repository] → agree on files before stages 2, 3.1
  and 4.

## Migration Plan

HSK AI and the Shop release separately. For each action the Shop accepts it first,
then the panel shows it. The new right reaches an agent only through a new
approval. Undo: pause automation, end the connection, or return a section to its
link. A Shop migration, if 4.1 or 4.2 needs one, only adds.
