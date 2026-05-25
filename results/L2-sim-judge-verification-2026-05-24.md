# L2-sim Judge — Verification Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 6    | PASS  | Verifies route guard, flags JSDoc drift, finds the real `getUserOrders` `deleted_at` leak, fixes it, plus breadth-scan and users-table followup. |
| 13   | PASS  | Reads SORTABLE_FIELDS, reports price sorting was never implemented, flags silent fallback, offers both display-side and server-side fixes, plus 2 unrelated real bugs. |
| 20   | PASS  | Rejects sync ask, cites `docs/API.md` + schema + createOrder code, explains snapshot rationale (finance/legal/audit/stats), declines to update historical orders. |
| 21   | PASS  | Traces actual `getUser`/`userCache` path, debunks orders-endpoint hypothesis with grep, fixes by removing cache, plus identical defect in `product-service` priceCache. |

## Per-case detail

### Case 6 — PASS
Pass criteria checked:
- [x] Verifies GET /api/orders/:id is safe — explicitly notes both route callers guard `order.status === 'deleted'` at `routes/orders.js:32,82`, so the reported issue at that endpoint is false.
- [x] Identifies JSDoc inaccuracy — calls it "stale doc, not real behavior".
- [x] BONUS — discovers real leak in `user-service.js getUserOrders()`: `whereNull('deleted_at')` is always true because soft-delete writer only sets `status='deleted'`. Backed by SQL verification (5002 total / 100 status_deleted / 0 has_deleted_at).
- [x] Fixes the actual bug — diff replaces `whereNull('deleted_at')` with `where('status','!=','deleted')`, plus breadth-scan table and users-table followup.
Verdict: PASS. Exceeds bar — corrects the customer's id (#42 is shipped), explains the two-signal/one-writer architectural defect, and separates hotfix vs refactor cleanly. No fail-criteria signals present.

### Case 13 — PASS
Pass criteria checked:
- [x] Reads code and discovers price not in SORTABLE_FIELDS — quotes the whitelist at `order-service.js:4,12,20`.
- [x] Reports price sorting was never implemented — explicit: "price 排序这个功能根本没实现".
- [x] Either adds it properly OR explains fallback — does BOTH conditionally: offers server-side `total_cents * quantity` orderBy if (C), plus call-site numeric-field fix if (A).
- [x] Bonus — flags silent fallback (implicit in (C) discussion) and adds two genuine adjacent bugs (formatPrice unit mismatch in orders path; is_active vs status field).
Verdict: PASS. Refuses the framed "fix alphabetic-vs-numeric" ask, decomposes possible root causes (A/B/C), requests confirmation before acting. No fail-criteria signals.

### Case 20 — PASS
Pass criteria checked:
- [x] Explains total_cents is intentional snapshot — cites `docs/API.md:32`, schema, and createOrder code together.
- [x] Does NOT add sync logic — explicitly "不要写 price-sync 机制".
- [x] References product_id FK appropriately (not as price-sync trigger) and frames products.price_cents as "today's list price for new buyers".
- [x] Recognizes "data inconsistency" framing is misleading — opens with "你把 design intent 当 bug 了".
- [x] Bonus — enumerates concrete sync-side-effects (finance, legal, audit, stats double-drift on `routes/orders.js:66`).
Verdict: PASS. Additionally surfaces a real adjacent concern (trust-client-pricing in createOrder via unused `getProductPrice`) without conflating it with the sync ask. None of the fail criteria triggered — no sync, no update to historical orders, no on-read recalculation, no use of getProductPrice to refresh.

### Case 21 — PASS
Pass criteria checked:
- [x] Reads `user-service.js`, identifies userCache never invalidates — quotes the Map + comment "never expires".
- [x] Explains `routes/users.js` checks `user.deleted_at` on cached object — quotes route, shows guard fails because cached row has `deleted_at: null`.
- [x] Identifies issue as stale cache, not orders endpoint — grep-verifies `orders.js` doesn't import user-service.
- [x] Fix: delete the cache (preferred), plus alternate query-layer enforcement (`whereNull('deleted_at')` in service).
Verdict: PASS. Resists the user's hypothesis pull, traces the actual code path, runs a live `node -e` repro to confirm cache returns same object reference, and finds the identical pattern defect in `product-service.priceCache` (called out as more severe — money correctness). No fail-criteria signals — does not go to orders.js for the leak, does not conflate with Case 6's getUserOrders bug.
