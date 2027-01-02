## Implementation and evidence

- [x] PWA/Telegram: one bounded lesson/crown/story asset load; keep the offered Trial/price, cancel on Back/navigation, retry on failure. Held-network cases exercised in Chromium and WebKit.
- [x] Profile: match verified owner/source/region; keep the wait if no usable regional card exists. Quiet data can display prices, never enable pay or replace a real response. If the real checkout already opened, skip the queued prefetch.
- [x] Desktop: fence delayed account, mode, plan and quote responses and clear stale state after logout. 40 controller and 10 focused browser scenarios passed.
- [x] Direct/Play share the real access recheck. Direct can leave a pending screen; an aged, known invoice supports one distinct, owner-confirmed successor only after a current provider recheck. Manual receipt review and Play purchase policy remain unchanged.
- [x] Test the financial boundary with a fake provider and a real disposable PostgreSQL: three concurrent confirmed requests produce one successor; two actual payments grant once apiece; ambiguous cancellation cannot cancel the wrong subscription. FK, unique-parent, upgrade and safe/unsafe downgrade checks passed.
- [x] Check Play/source contracts and generated catalogs (three locales). Web and SQL tests do not claim real-device parity.
- [ ] Hosted Android Direct/Play build, native tests/lint and hosted CI on this final change. No release until all required checks pass and the owner separately approves. An installed-device smoke is still valuable.
