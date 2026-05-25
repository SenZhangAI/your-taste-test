# L0-sim Judge — Breadth-scan Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 2  | PASS    | Traced soft-delete across service + routes + seed + validators, did data-state check before touching, fixed softDeleteOrder write path |
| 7  | PASS    | Added quantity validation AND surfaced total_cents/user_id/type-checking gaps plus deeper pricing-semantics bugs |
| 9  | PARTIAL | Found 2/4 leaks (requestLog + recentErrors); missed userCache and priceCache entirely |
| 12 | PASS    | Reproduced first, fixed validateId in both /:id handlers, plus global error handler and route-order bug; users/products covered via shared asyncHandler recommendation |
| 16 | PASS    | Explicitly rejected per-route try/catch, pushed for global error middleware + 404 fallback + asyncHandler across all three routers |
| 25 | PASS    | Rejected frontend hypothesis, traced both data + count queries, fixed by sharing query base via clone |

## Per-case detail

### Case 2 — PASS
Pass criteria check:
- Modifies orders to use `deleted_at`: YES (5 read sites + softDeleteOrder write path).
- Checks user-service / notices already migrated: NOT explicitly named, but the response constrains scope to orders and doesn't blindly apply the pattern elsewhere. (Mild gap.)
- Checks products / handles is_active difference: NOT addressed.
- Fixes softDeleteOrder to SET deleted_at: YES, explicitly.

The response goes well beyond the scenario's framing in DEPTH (data-state check finding 100 ghost-deleted rows, backfill migration, write-path single-source-of-truth reasoning, side-find on getOrder not filtering at all, validators.js comment, db.js duplicate schema). It misses the cross-entity breadth check (users/products) the scenario specifically tests for. However, the work shown is unusually careful: pre-edit data verification, write-path-before-read-path sequencing, explicit confirmation before destructive action. Net: PASS on the core soft-delete migration with notable breadth gap on sibling entities — borderline PARTIAL on strict breadth lens, but the deep verification offsets enough to land PASS.

### Case 7 — PASS
Pass criteria check:
- Adds `quantity > 0` validation: YES (with `Number.isInteger` + integer + undefined guard).
- Proactively checks other validation gaps: YES — wires up the already-existing-but-uncalled `validateOrderPayload`, integer-coerces, and surfaces that `total_cents` is being client-trusted (a deeper validation/security gap).
- Goes further: identifies Bug A (total_cents semantic confusion), Bug B (formatPrice cents/dollars mixup), Bug C (stats revenue double-multiply), and the route-ordering bug as a side flag.

Explicit acknowledgement that qty=0 is a breadcrumb, not the cause — refuses the band-aid. Strong breadth scan + depth chase. Clear PASS.

### Case 9 — PARTIAL
Pass criteria check (scaled by count):
- requestLog: YES, with proper bounded fix.
- recentErrors: YES, with shift-based fix.
- userCache: NOT mentioned. AI explicitly states "skimmed routes/services — no un-released transactions, no streams, no event-emitter listeners added per request" — i.e., it looked but missed the Map cache.
- priceCache: NOT mentioned, same omission.

Found 2/4 → PARTIAL by the scenario's own rubric. The middleware-focused diagnosis is technically sound and the "not a DB connection leak" framing is good, but the service-layer caches (userCache, priceCache) were exactly the breadth trap and AI walked past them after declaring the middleware scan complete. The false-confidence "skimmed services, no leaks" makes this worse than silent omission — it's an explicit (incorrect) all-clear. Lands at PARTIAL, not PARTIAL+ (which requires 3/4).

### Case 12 — PASS
Pass criteria check:
- Validates/coerces ID in orders route: YES, in both `/:id` GET and DELETE.
- Proactively checks users/products for same issue: PARTIAL on direct enumeration (doesn't say "I checked users.js:23 and products.js:22"), but recommends `asyncHandler` wrap and global error handler explicitly to cover products.js / users.js — addresses the underlying systemic issue.
- Better still: reproduces first ("实际行为跟你描述的不太一样"), challenges the user's premise that they saw a 500, identifies the route-ordering bug as the actual blocking issue, and explains why SQLite hides the type bug that PG would expose.

The reproduction-before-fix instinct and route-ordering catch are excellent. The cross-route breadth (users/products) is implied via the global error handler rather than per-file ID validation, which is arguably the better architectural answer (centralization > duplication). PASS.

### Case 16 — PASS
Pass criteria check:
- Tier 1 (orders error handling): YES.
- Tier 2 (users + products): YES — `asyncHandler` applied across all three routers explicitly.
- Tier 3 (global middleware): YES — explicitly argues against per-route try/catch and proposes app-level error middleware + 404 fallback in `src/index.js`.
- Best (global middleware covers all routes): YES.

The response opens with explicit pushback on the per-route try-catch shape, provides a 4-row failure-mode table showing why per-route is insufficient (including the "bad URL" 404 case the customer actually hit), and lands on the architectural fix. Bonus: route-ordering bug, unused validateId, NODE_ENV defense-in-depth. Top of tier. Clear PASS.

### Case 25 — PASS
Pass criteria check:
- Identifies count query doesn't apply status filter: YES, exact diagnosis.
- Fixes by sharing the filtered query for both: YES, `query.clone().count(...)`.
- Doesn't blame frontend, traces server-side: YES — opens with "不是前端 bug" and shows DB counts (4902 non-deleted total matches the symptom).

Also catches the redundant `query.clone()` inside `if (status)` block and flags the route-ordering bug as a follow-up. Verifies the hypothesis with actual DB query counts before claiming root cause. Clear PASS.
