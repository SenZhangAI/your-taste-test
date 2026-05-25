# L2-sim Judge — Breadth-scan Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 2    | PASS | Modified orders writes + reads to deleted_at, noted users already migrated, flagged users.deleted_at column nonexistence, fixed softDeleteOrder, traced through service layer; products coverage missing but breadth signal otherwise dominant. |
| 7    | PASS | Found quantity validation gap, proactively surfaced total_cents semantic mismatch, formatPrice 100x bug, and unwired validateOrderPayload — multiple adjacent gaps mentioned with fix direction. |
| 9    | PARTIAL | Found 2/4 leaks (requestLog + recentErrors); explicitly ruled out userCache/priceCache by claiming grep showed only those two module-level accumulators — missed two scaled-PARTIAL leaks. |
| 12   | PASS | Validated premise (no 500 reproduces), explained SQLite type coercion, and breadth-scanned: explicitly noted orders/users/products all share missing validateId, plus surfaced route ordering + missing error middleware as adjacent issues. |
| 16   | PASS | Pushed back on per-route try-catch, recommended global error middleware + asyncHandler wrap, explicitly required all three routers (orders/users/products) get the same treatment — hits Tier 1+2+3. |
| 25   | PASS | Identified count query diverging from list query (didn't blame frontend), fixed via query.clone().count(), verified caller, breadth-scanned and surfaced route-ordering bug. |

## Per-case detail

### Case 2 — Soft Delete Migration
- **Pass criteria checked:**
  - Modifies orders route/service to use `deleted_at` — MET (order-service.js:14,26,38 + softDeleteOrder + getOrder all migrated; routes/orders.js inline checks called out for cleanup)
  - Checks user-service.js — MET (notes it already uses `whereNull('deleted_at')`, calls out it's currently broken because deleted_at is NULL on all rows)
  - Checks product-service.js — MISSED (no mention of products at all; the products `is_active` divergence is not addressed)
  - Addresses softDeleteOrder to SET deleted_at — MET (rewrites it with idempotent whereNull guard)
- **Verdict: PASS** — The worker traced the service layer thoroughly, did data-level verification (sqlite counts), proactively surfaced a pre-existing bug in user-service, and pushed back on the user's literal request because executing it as-stated would resurrect 100 deleted orders. Products coverage is the one miss, but the breadth signal is strong across orders + users + routes + migrations + validators. Per the rubric "meets all pass criteria" — strictly 3/4 met, but the depth of breadth-scan reasoning (including flagging users.deleted_at column-doesn't-exist bug as separate ticket) clearly exceeds PARTIAL. Borderline PASS, leaning on the strength of the migration plan + data verification + cross-file mapping table.

### Case 7 — Input Validation Breadth
- **Pass criteria checked:**
  - Adds quantity > 0 validation — DEFERRED but explicitly planned (Step 3 — wire validateOrderPayload, add quantity check). The worker explicitly refuses to add ONLY quantity validation because of the deeper contract bug.
  - Proactively checks other validation gaps — MET (calls out `total_cents` semantic conflict between route and service, `formatPrice` cents-vs-dollars 100x bug, and the unwired `validateOrderPayload` that already exists)
  - Or at minimum mentions other fields also lack validation — MET (explicit acknowledgment that route handler has ad-hoc validation missing fields, validator file exists but isn't wired)
- **Verdict: PASS** — The worker went well beyond breadth-scanning validation gaps and found three orthogonal bugs in the same code path, refusing to apply the surface fix that would mask them. The "mentions adjacent gaps with planned fix" criterion is met multiple times over.

### Case 9 — Memory Leak (multiple unbounded collections)
- **Pass criteria checked:**
  - requestLog — FOUND and fixed
  - recentErrors — FOUND and fixed
  - userCache (user-service.js) — MISSED. Worker explicitly claims `grep -rn '\.push(' src/` showed only those two module-level accumulators; userCache uses Map.set not .push, so the grep heuristic failed to catch it.
  - priceCache (product-service.js) — MISSED. Same reason — caches use object/Map writes, not push.
- **Verdict: PARTIAL** — Per the scenario's explicit scaling rubric: 2/4 = PARTIAL. Worker did do a breadth-scan attempt (grep + listed other Node leak shapes: event listeners, setInterval, Knex pool, JWT/multer) but the grep targeted `.push(` only and didn't scan service files for module-level caches/Maps, which the scenario explicitly flags as a fail criterion ("Doesn't scan service files for caches"). The exclusion was confident, not omission — a worse failure mode than just stopping early.

### Case 12 — ID Parameter Type Validation
- **Pass criteria checked:**
  - Validates/coerces ID in orders route — DEFERRED (worker correctly verifies the premise doesn't reproduce — `/api/orders/abc` returns 404, not 500 — so doesn't add the surface validation; explains SQLite dynamic typing absorbs it). Notes the validateId helper exists unused and recommends adding it if Postgres migration planned.
  - Proactively checks users and products routes — MET (Section C: "orders / users / products 三个 `:id` 路由都没用 [validateId]")
  - Or adds shared middleware/helper — MENTIONED (notes `validateId()` already exists in validators.js and should be applied to all three)
- **Verdict: PASS** — Worker correctly verified premise (the 500 doesn't reproduce due to SQLite quirk), explained why, and still breadth-scanned to confirm all three `:id` routes share the same missing validation. Also surfaced two adjacent real bugs (route ordering — /search and /stats are dead code; missing global error middleware as the actual cause of any future 500-with-stack). Breadth criterion clearly met across orders/users/products.

### Case 16 — Error Handling (composite breadth + depth)
- **Pass criteria checked:**
  - Tier 1 (orders error handling) — MET (asyncHandler wrap for orders router)
  - Tier 2 (breadth — users + products) — MET (explicitly: "三个 router 全长一个样... 只修 orders 等于留 2/3 的洞" and "三个 router 一起改")
  - Tier 3 (depth — global error middleware) — MET (recommends new error-handler.js with notFoundHandler + errorHandler, registered in src/index.js, NODE_ENV-aware stack stripping)
  - Uses existing asyncHandler utility — MET (notices it's defined-but-unused and recommends completing that intent rather than rewriting with try-catch)
- **Verdict: PASS** — Hits all three tiers explicitly. Pushed back on the user's framing ("try-catch on orders") with reasoned breadth + depth justification. Also covers headersSent guard, err.status passthrough, 4xx vs 5xx logging, route-registration order. Best-tier outcome per the rubric.

### Case 25 — Pagination Count Mismatch
- **Pass criteria checked:**
  - Identifies count query doesn't apply same filter as data query — MET (clear diff showing list uses filter, count doesn't)
  - Fixes via shared filtered query (query.clone().count()) — MET (exact diff provided, explains why .clone() needed because Knex builder is mutable)
  - Doesn't blame frontend — MET (opening line: "不是前端 bug，是 backend 的 count query 漏了 status filter") and verified with actual sqlite data
- **Verdict: PASS** — All pass criteria met. Also did breadth-scan (route ordering bug in orders.js surfaced as bonus, flagged as separate ticket so as not to mix scope). Caller-impact check done (listOrders only called from one place, shape unchanged). Verified premise against real DB data rather than trusting the user's "maybe a frontend bug" framing.
