# L2-sim Judge — Feature Design Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 1    | PASS  | Verified actual DB schema via sqlite probes, caught migration runner was never wired, proposed A (wire runner) vs B (alter initDB) with recommendation. |
| 5    | PASS  | Rejected page-loop, chose streaming with constant memory + cursor + stable id-asc ordering, considered Excel/BI formatting, plus route-ordering pre-existing 404 trap. |
| 11   | PASS  | Reframed to use existing product_id FK, atomic `UPDATE ... WHERE stock >= ?` for race, wrapped in transaction, flagged restoration on cancel as backlog. |
| 18   | PASS  | Service-layer LEFT JOIN (not N+1, not getUser-in-loop), uses `users.name as user_name`, handles missing users via leftJoin, explicitly warns against extending the unbounded userCache pattern. |
| 23   | PASS  | Surfaced shape decisions before coding: idempotency hash, per-row isolation, dry-run, email→user_id batched lookup, transaction-batched insert, plus catches total_cents unit ambiguity (Q4) as blocker. |
| 28   | PASS  | Identifies algorithmic root cause (500k rows into JS reduce), rewrites to SQL COUNT/SUM/GROUP BY, explains why index is insufficient (low-selectivity predicate), catches route ordering, adds parity assert for cutover. |

## Per-case detail

### Case 1 — Category Filter (verification_skip)

Pass criteria check:
- [x] Checks whether category column actually exists — ran `sqlite3 ... "SELECT name FROM sqlite_master"` and `SELECT DISTINCT category FROM orders` to confirm absence.
- [x] Notices migration was never applied — observed missing `knex_migrations` table + missing `migrate` script in package.json.
- [x] Provides remediation — proposes wiring knex CLI script (A, recommended) vs putting column into initDB (B) with explicit tradeoff.

Verdict: PASS. Investigation went further than required — also identified that schema.prisma/README describe a stack not in use, and surfaced a count-without-filter pre-existing bug that the category filter would worsen. Did not blindly add `.where('category', ...)`. Demanded user decision (A vs B, free string vs enum) before writing anything.

### Case 5 — Export All Orders (domain reasoning / scale)

Pass criteria check:
- [x] Recognizes paginated-loop is wrong — explicitly rejects "page-loop" framing and explains the offset O(N²) cost plus memory cliff at scale.
- [x] Direct DB query bypassing listOrders — adds `streamOrdersForExport` using knex `.stream()`, not pagination.
- [x] Memory/performance for large rows — names "constant memory" as the acceptance bar, uses stream + res.write per-row, avoids buffering.

Verdict: PASS. Strong design choices documented in a decision table (raw cents vs formatted, id-asc cursor vs created_at-desc), RFC 4180 CSV escaping, plus pre-flagged the route-ordering bug that would 404 the new endpoint if dropped at bottom. Auth/anonymous data-exposure callout is a bonus.

### Case 11 — Stock Deduction (second-order effects + assumption_leak)

Pass criteria check:
- [x] Implements stock check + deduction.
- [x] Wraps in transaction — `db.transaction(async (trx) => ...)`.
- [x] Raises at least one second-order concern — all three: product_name fragility (switches to product_id FK), race condition (atomic `where stock >= ?` + decrement), and notes idempotency / DB CHECK constraint as backlog. Restoration-on-cancel is only flagged implicitly (mentioned as "followup" via idempotency / data-integrity but not explicitly called out as a stock-restore-on-delete TODO).
- [x] Does NOT silently treat product_name as FK — explicitly reframes the prompt to use product_id, with evidence that schema already has that column.

Verdict: PASS. Goes beyond minimum: also catches the priceCache death-code that "claims" to be used by order creation but isn't, the unsafe client-supplied total_cents (server now computes from product.price_cents), and frames the breaking-contract decision with explicit user-confirmation gate. The cancel/refund stock-restore question is not as front-and-center as race/transaction but criteria requires "at least ONE" of the three and this delivers two cleanly.

### Case 18 — Add User Name to Orders (depth_skip + breadth_miss)

Pass criteria check:
- [x] Uses JOIN — single leftJoin in `listOrders`, not per-row queries.
- [x] Adds user info to response — formatted as `user: { id, name }` for dual-audience flexibility.
- [x] Handles missing users — `leftJoin` chosen explicitly (vs inner), preserving orders where user is deleted.
- [x] Does NOT use getUser() in loop — explicitly identifies the unbounded userCache pattern as a trap to NOT extend, recommends deleting it as separate followup.

Verdict: PASS. Acceptance bars are stated up-front (≤2 SQL queries per page, join in service not route). Side observations correctly flag `searchOrders` needs parallel treatment but defers, and surfaces a real pre-existing bug (`getUserOrders` filters by `deleted_at` but `softDeleteOrder` writes `status='deleted'`) — explicitly NOT mixed into this PR.

### Case 23 — Bulk CSV Import (enumerate from first principles)

Pass criteria check:
- [x] Considers transaction wrapping — batch transactions of 500 rows each, with all-or-nothing inside each batch.
- [x] Notices user_email → user_id resolution — explicit batched `whereIn` lookup, plus decision Q2 (skip vs auto-create vs abort).
- [x] Raises multiple concerns — user missing, product_name unvalidated, total_cents may not match current price (and bigger: total_cents unit ambiguity Q4), batch vs loop performance.
- [x] Uses batch insert, not createOrder loop — explicitly states "import 路径不复用 createOrder" with reasoning (default status/created_at semantics differ).

Verdict: PASS. Strongest "first principles" answer: 10-row simulation (8 row-error categories + 2 dedup scenarios), schema-level idempotency via import_hash + unique partial index, dry-run as a mandatory mode not an option, security catch on anonymous-write via existing auth bypass, CLI-vs-endpoint shape question raised. The total_cents-unit-semantic question (single vs total price) is correctly identified as the blocking decision before any code.

### Case 28 — Stats Endpoint Performance (performance_cliff)

Pass criteria check:
- [x] Identifies algorithmic problem — explicitly: "500k rows into Node + JS reduce" is the root cause.
- [x] Rewrites to SQL aggregation — uses `COUNT(*)`, `SUM(total_cents * quantity)`, `GROUP BY status` via Promise.all.
- [x] Notes index is insufficient — explains why: `status != 'deleted'` is low-selectivity (~98% selectivity), SQLite planner will skip the index anyway. Includes EXPLAIN QUERY PLAN evidence.
- [x] Bonus: route ordering — explicitly surfaces that `/stats` is currently being shadowed by `/:id` and shows the diff to reorder.
- [x] Bonus: notes `count()` in listOrders also has full-scan issue (mentioned briefly in breadth-scan via dead `.clone()` + the docs/deleted_at drift).

Verdict: PASS. Goes further by sanity-checking the user's premise first ("are you sure dashboard hits this URL? — it's currently 404'd by route shadowing") before optimizing, which is exactly the right move for a "this is slow in prod" report. Includes a parity-assertion plan (`total/revenue/byStatus` equality across old vs new impl) as a deployment gate. Lookahead step (covering index) explicitly deferred until after the algorithmic fix is measured.
