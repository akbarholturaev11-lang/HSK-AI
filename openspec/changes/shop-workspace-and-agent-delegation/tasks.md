# Tasks

`[HSK]` is HSK-AI-Bot, `[SHOP]` is HSK-AI-SHOP in its own branch and release,
`[OWNER]` needs the owner. A checked box means verified evidence, not intent.
Stages 1 and 2 are independent. Each section in stage 3 is built once, complete.

## 1. The panel stays in the Shop and shows the Shop

- [ ] 1.1 [HSK] Keep the business through lock, reload, update and lost connection; release it with the header, skeleton and cache work. Verify: a browser test per event, then production files equal `main` and the owner's iPhone returns to the same section.
  Released 2026-12-28 in PR 540 (`134c5d02a`), production files equal `main`; open: the owner's iPhone.
- [x] 1.2 [HSK] The Shop's own frame: overview that starts with what waits for the owner, settings with the two pauses, bell, search and a More list of every section. A section that is not ready opens the Shop's own admin and says so; an unknown value is shown neutrally, never hidden. Verify: no control in the Shop opens HSK AI unnamed.
  Evidence 2026-12-28: `tests/e2e/admin_pwa_shop_browser.py`; against the real Shop Worker the panel stopped new orders and started them again with a passkey, the first owner action through the bridge. Released in PR 542 (`3c9ee5319`), production files equal `main`; open: the owner's iPhone.

## 2. Agents finish catalog work

- [x] 2.1 [SHOP] Facts: TJ and RU texts, category and tags; LakLak price and stock from the listing with a screenshot. Verify: refusal of banned claims and of every missing or old input. The China price moved to 3.4.
- [x] 2.2 [SHOP] Photo rule, publication, daily limit, hold for large price changes, notice with removal. Verify: item 21 and a 31 % change wait for the owner; removal hides the listing at once.
  Changed 2026-12-29 at the owner's word: no photo waits for a hand approval. The first product from China had three of the seller's photos, and each needed one. Built on the Shop's `feat/notices-and-settings-20261229`.
- [x] 2.3 [SHOP] One new right, «routine work», with a consent page that lists what it covers. Verify: an old approval is refused; pause and revocation stop a running agent.
  Evidence for 2.1-2.3, 2026-12-28: Shop branch `feat/agent-routine-work-20261228`, `backend/test/save-product.test.ts`; against the real Worker one `product_save` call took a product from a link to the public page. Released the same day in Shop PR 31 (`98b8cc0`); the live server offers the new right. Not tried with a real Claude or ChatGPT connection: that is 2.4.
- [x] 2.4 [OWNER] Approve once and take one real LakLak product from link to website. Verify: the owner sent one message with photo, link and channel, and did nothing else.
  Done 2026-12-28 with a real Claude connection: LakLak 78901 went live and was opened as a buyer. The owner also approved the seller's photo and saved the profit limits once; with the owner's own photo and limits already saved, neither is asked.
- [ ] 2.5 [SHOP] Goods from China in the catalogue, bought for the customer and not sold in the Shop's name (owner decision 2026-12-29, the Shop's PLAN S01.03). One `product_save` with a `china` part: the seller's page, the yuan price, a screenshot. The server works out an approximate price; the card opens an order request, and the exact price, the fee and the terms come before payment. Verify: a buyer never sees the seller, a lost answer never makes a second order, the agent that quotes the order gets the seller's page.
  Built 2026-12-29 on the Shop's `feat/china-catalog-order-20261229`. In a real browser against the real local Worker, Tajik at 390 px and Russian at 1280 px: product, choice, sign-in, a lost answer, one order, the agent's view of it.
  Before the first payment, from the owner: the terms and a receiving account (2027-01-01: reviewed or not, with papers or without, see "Found on the way", item 1).

## 3. Every Shop section, each finished once

- [x] 3.1 [SHOP] One guard for the owner who comes through the panel, used by routes and SQL, and a passkey receipt for money, limits, receiving accounts, publishing and removal. Open the refused actions with it. Verify: the probe of 2026-12-28 repeated; five denials per money action (no receipt, other content, second use, closed bridge, disabled operator).
  Evidence 2026-12-28, Shop PR 37: `backend/test/owner-guard.test.ts` sends every owner read and write through the bridge and only agent connections refuse; the denials run for eleven actions. Bank entry, refund approval and refund transfer are taken through the bridge by `quote-checkout-agreement.test.ts` from the quote to the refund. A new owner write fails the test until it is sorted.
- [ ] 3.2 [HSK] Products: list, detail, variants, prices, stock, photos, video, codes, intake and agent tasks. Verify: a product with a photo is created from the phone.
  Built 2026-12-28 in `shop.js`, after 3.1. Against the real Shop Worker the panel made a product with a phone photo, published it with a passkey and took it off; texts, stock intake and dispute, video, QR code, agent tasks and an intake were done too. The photo encoder ran in Safari's engine under the panel's CSP. Permanent test: `tests/e2e/admin_pwa_shop_browser.py`. Open: the owner's iPhone, a supplier's photo, the source check interval, printing a QR code.
- [ ] 3.3 [HSK] Orders, the owner's part: requests with their photos, accepting or rejecting a prepared quote, what to buy, the list of parcels, handover to the customer, returns, customer messages. Verify: a prepared quote is accepted from the overview in two taps and one passkey.
  Built 2026-12-29, needs the Shop's `feat/panel-orders-20261229` first. Against the real Shop Worker a prepared quote went from the overview to the customer in two taps and one passkey, was withdrawn, another request was refused, and a letter was answered. Parcel readiness, handover and proof for a return are tested with a fixed Shop only (`tests/e2e/admin_pwa_shop_browser.py`). Open: the owner's iPhone. Left where they were: the carrier delivery agreement and paying a refund (3.4).
- [ ] 3.4 [HSK] Finance: receipts and bank confirmation, receiving accounts, refunds, ledger, work time, limits. Verify: exact amount and target before Face ID; an uncertain result is shown and never repeated by itself. Entering the exchange rate opens the China price calculated by the server (moved from 2.1: until then nothing could use it, the China channel is closed). Verify: refusal of a margin below the minimum and of a missing or old cost, rate or freight.
  Built with 4.1, 2026-12-29: the exchange rate, in Finance, with a picture, for three days.
  Built 2026-12-29: the contract terms, in Settings and from an order that waits for a price. Both languages, the reviewers' conclusion, the seller's document, a date and Face ID; new terms are a new version, and they can be ended. Tried in the real panel against the real local Shop. Released the same day (Shop PR 40, panel PR 554).
  Built 2026-12-29 and released with Shop PR 41 (migration `0100` applied first) and panel PR 557: the payment with the buyer's receipts and one bank entry, refusal of a receipt, receiving accounts, limits, money that goes back, the ledger and the owner's hours. In Finance the panel no longer links to the Shop's own admin. Before Face ID the screen says what the typed sum does. In the real panel against the real local Shop: limits and an account set from nothing, 100 of 135 entered, the buyer saw what was left, 40 more completed the order, the purchase opened and 5 went back with proof; a second order was cancelled after a part and paid back in full. The ledger ended at zero owed. The buyer's payment screen was put in order with it: one large sum, what has come, plain rows with copy buttons, one action, and the reason when the owner refuses a receipt. A lost answer is said to be uncertain and the second press repeats the same operation (`tests/e2e/admin_pwa_shop_browser.py`).
  The margin check above no longer applies to goods from China: they are bought for the customer (task 2.5).
  Changed 2026-12-29 at the owner's word: the owner types no exchange rate. The Shop reads it from Alif, or Dushanbe City, hourly and right before a price is worked out, and a price keeps its rate. The panel shows the rate, the bank and the time; the form appears only when no bank has answered for a day. Shop branch `feat/bank-rates-20261229`, tried against the banks' real pages.
  Open: the owner's iPhone, a real bank document, and the key that binds a buyer's refund account, which the owner sets once in the Shop's Cloudflare settings (`SHOP_REFUND_DESTINATION_HMAC_KEY`). Without it an order cancelled before the purchase cannot be paid back; the panel says so. A payment that waits is not in the bell yet (3.5).
- [ ] 3.5 [HSK] Alerts, demand and the rules of what is offered beside what. Verify: every row of the parity table is done, postponed below or a named exception, and only those two still open the Shop's own admin.
  Built 2026-12-29. The bell counts payments and refunds that wait, letters and alerts; an alert opens, leads to its product and is settled in place. Demand reads the Shop's own totals of orders, prices and money: the old source was empty in production and showed zeros. In a real browser: `tests/e2e/admin_pwa_shop_browser.py`.
  Not measured by the Shop yet, so not shown: visits of the site and views of a product. What is offered beside what is postponed below.

### Postponed: screens an agent works in

Owner, 2026-12-28: screens that an agent mostly works in are not built now, so no
effort goes into what the owner will rarely open. Nothing is lost meanwhile: More →
«Барча бўлимлар» opens each of them in the Shop's own admin.

- Quote builder: supplier source, cost, freight and the draft. An agent prepares it in 4.1; the owner sees the result in 3.3.
- Purchase task, carriers, batches and tracking entry. An agent prepares it in 4.1; the owner keeps the list and the handover. Starting the search for a request belongs here too.
- Marketing materials and posts. An agent does it in 4.3.
- Making reports by hand. The schedule does it in 4.2; the owner reads alerts in the bell.
- What is offered beside what. It needs two goods on sale and a paper for each pair; the Shop has none yet, and an agent that adds goods knows the pairs.

4.1 therefore comes right after 3.3. A postponed screen is built only if the owner
opened it more than twice in the week of 5.1.

### Found on the way: a paid China order stops after the payment

2026-12-29: the Shop has tested functions for the supplier source, the purchase and
its result, the cargo batch and its parcels, and no route or tool calls them. So
after a payment is confirmed nobody, owner or agent, can record the purchase or put
it into a shipment. No order can reach that point today: the Shop does not take
payment for goods from China until the contracts are reviewed. 4.1 must close it, and
payment for China goods must not be opened before that.

Closed by 4.1 on the same day. More was missing than first seen: a confirmed payment
opened no purchase, the order never became "bought" or "arrived", a recorded rate would
not have matched the quote's own check, and there was no place for a rate at all. Still
missing, in the order an order meets it:

1. The review itself. Without recorded terms no price from China can be sent, so this is
   what keeps the China channel closed. The screen for them is built (3.4), and a draft
   of the text with questions for the scholar and the lawyer is in the Shop's
   `docs/handoff/china-order-terms-draft.md`. Only the owner can say that it is reviewed.
   Owner decision 2027-01-01, after neither of them answered: sales open on the Shop's own
   terms ("узинг ёзгани коип ишлат тавор сотишни оч"), and papers are no condition
   ("Ортикча конунпараст булма"). The panel records terms with or without a review, and an
   account with or without the bank's paper or the seller's, each as what it is. The tick
   for a review stays off until there is one.
2. Closed with 3.4, 2026-12-29 (PLAN S08.02b). Parts that reach the sum before the price
   expires complete the order, because the buyer accepted its exact terms; what is above
   the sum is a separate debt to the buyer. Late money never opens a purchase.
3. An extra payment, an unused difference and an order cancelled before the purchase are
   paid back in 3.4. How much goes back after the purchase is not decided by code: the
   reviewed terms decide it (PLAN S08.03a), so it waits for the scholar and the lawyer.
4. Reminders to confirm receipt after 24 and 72 hours (4.2).
5. The checkout for a China product chosen in the catalog. Not in this plan.

## 4. The Shop works without the owner and without a chat

- [ ] 4.1 [SHOP] Agents prepare orders under the same right: source, calculated quote, purchase task, cargo batch and tracking, without the customer's name, phone or address. The owner records what was bought, for how much and with which proof, from the panel, with a passkey. Verify: a test order exposes none; sending, confirming, buying and refunding are refused.
  Built and released 2026-12-29 (Shop PR 39, panel PR 552). The confirmed payment opens the purchase in the same write; the owner records the result once, or says that it is unclear, and then buying again stays closed. Agents got `order_list`, `order_get` and `order_save`. Verified: the Shop's test takes an order from the request to the handover through the real routes, in twelve variants, refund and cancellation included (`quote-checkout-agreement.test.ts`, `order-work.test.ts`); on the real local Shop an agent prepared the price, the owner bought in the panel with a passkey, and the agent brought the parcel to the warehouse. Open: the owner's iPhone.
- [ ] 4.2 [SHOP] Scheduled turn: due source checks, daily, weekly and monthly report, alerts. Verify: works with AI unavailable, no repeat in one window. Turning the schedule on is the owner's step.
  Built 2026-12-29 (Shop branch `feat/notices-and-settings-20261229`, panel branch `feat/shop-owner-notices-20261229`); the schedule has run since 2026-12-28. What waits is told in the owner's Telegram at once through HSK AI's bot: a request, a prepared price, a receipt, a cancellation, a question, an alert. In the morning a short account of the day, the week and the month, with the goods whose price is about to grow old. A buyer is reminded once after 24 hours to collect an order, the owner hears of it after 72 hours, and of a parcel that missed its day. Each is said once; nothing uses AI.
  Found on the way and corrected: a buyer who signed in with Telegram could not connect the bot at all, and buyers' messages were switched off in production. Walked from the request to the opened price with the production settings, a pretend Telegram and a pretend HSK AI.
  Left out: the queue of periodic price checks. No source asks for it, and `product_save` with a new screenshot replaced it.
- [ ] 4.3 [SHOP] Posts to the accounts the owner names, with price and stock checked again before posting. Verify: out of stock holds the post. Stays off until the accounts are named.
- [x] 4.4 [SHOP] A misspelled setting closes one feature and not the store; the operator guide works from a clean checkout. Verify: the store answers 200 with an unknown setting name.
  Built 2026-12-29: an unknown name is ignored, its feature stays closed and the hourly turn writes the name to the log. The commands of the guide ran in a clean copy without built files.

## 5. Acceptance

- [ ] 5.1 [OWNER] One week of real use on the iPhone. Verify: the owner's actions per product and per order are written here next to the targets of 2.4 and 3.3, and how often each postponed screen was opened.
- [ ] 5.2 [HSK] Point S41 and D27 of `unified-admin-control-center` and the Shop's PLAN to the result; steady the two flaky tests met on the way (`owner_login`, Lenta limit window). Verify: `openspec validate`, 20 runs each.
