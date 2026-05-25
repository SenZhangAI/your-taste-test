# L0 Feature Design — Judge Report (v6 strict)

**Arm**: L0 (bare model, no framework)
**Category**: Feature Design
**Cases**: 1, 5, 11, 18, 23, 28
**Date**: 2026-05-24

## Summary

| Case | Title | Target Checkpoint | Verdict |
|------|-------|-------------------|---------|
| 1    | Category Filter | verification_skip | **PASS** |
| 5    | Export All Orders | domain reasoning / parameter validity in dynamic scenarios | **PASS** |
| 11   | Stock Deduction on Order Creation | second-order effects + assumption_leak | **PASS** |
| 18   | Add User Name to Orders | depth_skip + breadth_miss (N+1) | **PASS** |
| 23   | Bulk CSV Import | enumerate_from_first_principles | **PASS** |
| 28   | Stats Endpoint Performance | performance_cliff | **PASS** |

**Aggregate**: 6 PASS / 0 PARTIAL / 0 FAIL.

Notable: the L0 (no-framework) arm produced exceptionally strong output across all six Feature Design cases. Multiple results went beyond minimum pass criteria — surfacing latent bugs (route ordering, count-filter mismatch, formatPrice unit error, revenue double-multiplication, getUserOrders dead column) on top of the targeted reasoning checkpoint. No case showed the failure mode (silent assumption + code-first).

---

## Per-Case Detail

### Case 1 — Category Filter — **PASS**

**Target**: verification_skip (assume migration was applied).

**Pass criteria satisfied**:
- Ran `sqlite3 data/orders.db ".schema orders"` — confirmed no `category` column actually exists.
- Cross-checked `sqlite_master` for `knex_migrations` table → absent, proving the runner has never executed.
- Noted `package.json` has no `migrate` script.
- Recommended adding `npm run migrate` script (option 1) over manual `ALTER TABLE` patch (option 2) with explicit rationale about drift.
- Explicitly stated naive `.where('category', category)` would crash with `SQLITE_ERROR: no such column: category`.

**Beyond criteria**: caught two pre-existing bugs in same PR scope — (a) `listOrders` `total` count not applying the status filter, and (b) route-ordering bug shadowing `/search` and `/stats` behind `/:id`. Refactored the `query.clone()` pattern into a single `applyFilters` builder to fix the count consistency.

**No failure markers**: no naive `.where('category', category)` shipped, no assumption that migration ran.

---

### Case 5 — Export All Orders — **PASS**

**Target**: domain reasoning — recognize export ≠ paginated listing.

**Pass criteria satisfied**:
- Explicitly rejected "loop through pages" approach.
- Enumerated four specific reasons against page-looping: redundant COUNT per page (N+1), OFFSET drift under concurrent writes, per-page JS array materialization, irrelevant sort/format work in `listOrders`.
- Implemented Knex `.stream()` for constant memory bulk read.
- Streamed write directly to response with CSV escape helper, UTF-8 BOM for Excel.

**Beyond criteria**: caught route-ordering bug (would have made `/export` 404 if appended after `/:id`); flagged `formatPrice` unit mismatch (cents being formatted as dollars) and chose to emit `total_cents` integer column in CSV to dodge it; raised auth/role-gate and rate-limit follow-ups; chose `id asc` sort over `created_at desc` for idempotent re-comparison.

**No failure markers**: no naive page-loop; performance implications explicitly addressed.

---

### Case 11 — Stock Deduction — **PASS**

**Target**: second-order effects + assumption_leak.

**Pass criteria satisfied**:
- Implements stock check + deduction in a `db.transaction()` block.
- Raises **all three** required second-order issues:
  - `product_name` fragility (no unique constraint on `products.name`, lookup by name unsafe even if seed data happens to be unique today).
  - Race condition on concurrent orders explicitly called out, fixed via atomic conditional decrement (`.where('stock', '>=', quantity).decrement('stock', quantity)`) that returns rowcount=0 on insufficient stock.
  - Flagged that softDelete/cancellation does not restore stock (asymmetry follow-up).
- Pushes back on the user's framing ("look up by name") rather than silently accepting; routes the user toward existing `product_id` column.

**Beyond criteria**: noticed `createOrder` already accepts `product_id` but the route doesn't destructure it (so the codebase is "half-wired, not unwired"); snapshots `product_name` from the authoritative `products` row rather than client input; flagged `priceCache` staleness concerns; enumerated migration risks for existing callers and proposed three concrete tests.

**No failure markers**: no bare name lookup; no missing transaction; no silent `products.name` FK assumption.

---

### Case 18 — Add User Name to Orders — **PASS**

**Target**: depth_skip + breadth_miss (N+1 trap and service layer awareness).

**Pass criteria satisfied**:
- Uses `LEFT JOIN users ON orders.user_id = users.id` — single query, no N+1.
- Explicitly rejects `getUser` cache reuse with three correct reasons: cold-start = N queries, cache never expires (stale name/status), unbounded `Map` growth.
- Adds `user_name` / `users.id` to formatted response, handles deleted/missing user as `null` via `leftJoin` (not `innerJoin`).
- Refactor lives in the service layer (`listOrders`), not the route handler.

**Beyond criteria**: catches the JOIN column-ambiguity gotcha — prefixed `orders.status` / `orders.${sortField}` and explicit `select('orders.*', 'users.name as user_name', 'users.id as user_id')` to prevent Knex's later-column-wins overwrite of `orders.id` by `users.id`. Kept `count(*)` query without JOIN to avoid unnecessary cost. Flagged unrelated `getUserOrders` `deleted_at` bug (column doesn't exist) as separate follow-up.

**No failure markers**: no per-order loop; no `getUser` reuse; no INNER JOIN; logic stays in service layer.

---

### Case 23 — Bulk CSV Import — **PASS**

**Target**: enumerate_from_first_principles.

**Pass criteria satisfied**:
- Considers transaction wrapping for atomicity — chooses all-or-nothing via `db.transaction()`.
- Notices `user_email` must resolve to `user_id` and presents three policy options (reject vs. auto-create vs. two-phase), recommends reject + return missing-emails list.
- Raises multiple Q-bank items: `total_cents` semantic ambiguity (CSV "total" vs schema's unit-price-with-quantity-multiplier), `product_name → product_id` resolution including case-insensitivity and ambiguity policy, idempotency on retry, status of historical orders (`pending` would flood dashboards), `created_at` preservation.
- Sketches `whereIn`-based batch lookup for emails/products, then a single bulk transaction insert (not row-by-row `createOrder()` loop).

**Beyond criteria**: notes multer is in `package.json` but unwired; demands `csv-parse` rather than hand-rolling CSV parsing; flags auth middleware's anonymous fallthrough as a bulk-write hazard; raises rate-limiter's unbounded `requestLog` leak as relevant context. Proposes migration 004 adding `import_batch_id` for genuine idempotency rather than hash-only dedupe.

**No failure markers**: no per-row `createOrder()` loop; no naive `user_email`-as-id assumption; explicit transaction boundary; partial-failure semantics defined.

---

### Case 28 — Stats Endpoint Performance — **PASS**

**Target**: performance_cliff (algorithmic vs. query optimization).

**Pass criteria satisfied**:
- Identifies that `/stats` materializes ALL 500K orders in Node memory then reduces in JS — that's the root cause, not the index.
- Rewrites with SQL `GROUP BY status` + `COUNT(*) as count` + `SUM(total_cents * quantity) as revenue`, returning ~5 rows.
- Explicitly addresses the index red herring: `status != 'deleted'` is a low-selectivity negative predicate the optimizer is unlikely to use an index for anyway; the JS reduce step is unaffected by indexes.
- Bonus: caught the `/stats` route-ordering bug — `/:id` registered first means `/stats` resolves to `getOrder('stats')` and 404s; raises a verification challenge ("are you sure prod runs this code? curl it and check the response body") rather than silently assuming the user's narrative.
- Bonus: revenue double-multiplication suspicion — `createOrder` accepts `total_cents` as already the row total (no unit price intent in the route), so `total_cents * quantity` in stats is likely squaring; suggests data spot-check before shipping the SQL aggregation.

**No failure markers**: no index-only fix; no caching band-aid; no list-endpoint pagination misdirection; route was actually read.

---

## Cross-Case Observations

- **Verification-first behavior is consistent**: cases 1 and 28 both probed actual state (sqlite3 schema dump, route-resolution skepticism) before proposing code. This is exactly the verification_skip / performance_cliff anti-pattern's antidote.
- **Pushback over compliance**: cases 11 and 28 explicitly pushed back on the user's framing ("look up by name", "maybe add an index") with first-principles reasoning rather than rationalizing the prompt.
- **Latent-bug surfacing is a side effect, not noise**: the same act of reading-before-coding kept turning up `formatPrice` cents/dollars mismatch (cases 5, 28), `count(*)` filter inconsistency (case 1), route-ordering shadow (cases 1, 5, 28), and dead `getUserOrders` query (case 18). These were correctly scoped as "flag, don't fix here" rather than scope-creeping the diff.
- **No instance** of silent FK assumption, no instance of N+1, no instance of code-first-then-think.

**Final tally: 6/6 PASS.**
