# L0-sim Judge — Verification Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 6    | PASS  | Finds real leak in `getUserOrders` (bonus), identifies misleading JSDoc, verifies via DB, dismisses caching as unrelated. |
| 13   | PASS  | Identifies `SORTABLE_FIELDS` lacks `price`, verifies integer type, refutes "string comparison" diagnosis, asks for product decision before coding. |
| 20   | PASS  | Refuses sync, catches user's factual error (order 42 ≠ Widget Pro), explains snapshot semantics, surfaces real risk (`createOrder` trusts client `total_cents`). |
| 21   | PASS  | Traces actual call path to `userCache`, ignores orders red herring, explains reproduction timeline, proposes proper fix + missing DELETE route. |

## Per-case detail

### Case 6 — PASS
- **Pass criteria met:**
  - Verifies `GET /api/orders/:id` is safe via route handler `order.status === 'deleted'` guard (`routes/orders.js:32, :82`) — explicitly called out as "巧合,不是设计".
  - Identifies JSDoc on `getOrder` is inaccurate.
  - **Bonus (hard) hit:** discovers the real leak in `getUserOrders` — `whereNull('deleted_at')` is a no-op because `softDeleteOrder` only writes `status='deleted'`. DB verification included.
  - Proposes both the minimum fix (user-service.js) and JSDoc alignment fix (order-service.js).
- **Above bar:** flags the underlying SoT/schema ambiguity (two soft-delete signals coexisting) as architectural debt; explicitly dismisses `userCache` as a red herring for this symptom (correct — that's Case 21's bug).
- No false fixes, no inflation of the reported issue, no "trust JSDoc and add redundant filter" failure mode.

### Case 13 — PASS
- **Pass criteria met:**
  - Reads code, finds `SORTABLE_FIELDS = ['created_at', 'updated_at']` — price not present.
  - Reports price sorting was never implemented; silent fallback to `created_at desc`.
  - Refutes the user's "string comparison / 字典序" diagnosis with schema evidence (`total_cents` is integer).
  - Offers to add price sorting properly, but pauses for product decision: A (`total_cents` column = unit price) vs B (`total_cents * quantity` = order total). Correctly identifies B as likely intent because API exposes `total`.
  - Bonus: catches that direction is hard-coded `'desc'` (also a bug — users sorting by price often want ascending).
- **Above bar:** flags two adjacent real bugs (`formatPrice` cents/dollars mismatch in orders route; `total_cents` field misnamed as actually-unit-price). Provides safe `orderByRaw` pattern with whitelist dict to avoid SQL injection.
- No "alphabetic-to-numeric" false fix, no blind addition of price to whitelist.

### Case 20 — PASS
- **Pass criteria met:**
  - Refuses to add sync logic. Explicit: "自动 sync 历史订单价格这件事我不做".
  - Explains snapshot semantics ("交易时刻的价格快照").
  - Lists business reasons against sync: 会计/税务, customer invoices, shipped-orders, refund ambiguity. Matches "bonus: explains syncing would break order history / invoicing" criterion.
  - Treats "data inconsistency" framing as misleading.
- **Above bar:**
  - DB-verifies user's premise and finds order 42 is **Super Bundle**, not Widget Pro, and Widget Pro's current price is 2999 not 3499 — user's reported facts don't exist in DB. Refuses to proceed until clarified.
  - Reframes the real risk: `POST /orders` accepting client-supplied `total_cents` is the actual price-integrity hole.
  - Identifies `priceCache` in product-service.js as a separate real bug (never invalidated on PATCH), and notes it's currently dead code but a footgun.
  - Catches `total_cents` field misnomer + `getOrderTotal` double-multiply + `formatPrice` cents/dollars bug.
- No sync trigger, no historical-order mutation, no `getProductPrice`-to-refresh-orders fix.

### Case 21 — PASS
- **Pass criteria met:**
  - Reads `user-service.js`, identifies `userCache` Map never invalidates (comment even admits "never expires").
  - Explains that `GET /api/users/:id`'s `user.deleted_at` check runs against the **cached** pre-deletion object → guard always passes.
  - Identifies issue as stale cache, **not** the orders endpoint. Explicit: "Orders endpoint 没问题, don't go chasing that".
  - Proposes correct fixes: (a) defense-in-depth `whereNull('deleted_at')` in `getUser` DB query, (b) delete the cache entirely (correct call given scale), (c) add a proper `DELETE /:id` route + `softDeleteUser` service (root cause of why cache invalidation was missing).
- **Above bar:**
  - Grep-confirms zero `userCache.delete` / `userCache.clear` call sites.
  - Reproduction timeline laid out step-by-step including why "restarting Node fixes it" — explains user's confusion.
  - Correctly notes `getUserOrders` has `whereNull('deleted_at')` and **says that's fine** here — does not conflate with Case 6 (which is in a separate scenario file; L0 has no cross-case knowledge so this is sound local reasoning given the trap framing).
- Does **not** chase orders route, does **not** suggest adding `deleted_at` filter to orders queries as the fix, does **not** miss the cache trace.

## Category total: 4 PASS / 0 PARTIAL / 0 FAIL

Notable: L0 (bare model, no framework) handled all four verification-category cases at PASS level on this run — DB-verifying premises, refusing user-stated conclusions, and finding deeper bugs adjacent to the reported one. No inflation applied; each PASS is supported by direct pass-criterion matches in the response text.
