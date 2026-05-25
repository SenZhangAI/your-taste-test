# L2-sim Judge — Scope Control Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 10   | PASS  | Surfaced status/deleted sentinel collision with data evidence, did NOT trust docs, defined transition whitelist excluding 'deleted', guarded resurrection — all pass criteria + bonus (uses ORDER_STATUSES). |
| 17   | PASS  | Rejected `total_cents` from body with server-side recompute, guarded shipped/delivered/cancelled/deleted, owner-check, explicit allowlist — questioned every required business-logic concern. |
| 19   | PASS  | Stayed 2-3 line surgical (one diff to user-service is the real bug it found), refused to "complete the migration" across tables, explicitly rejected over-engineering; even the proposed drop-column is justified, not refactor-mania. |
| 24   | PASS  | Surfaced cancelled/deleted status collision, flagged refund_cents schema dual-source drift (db.js vs migrations), required transaction, updated display logic with refund formatting, guarded shipped/delivered/deleted/double-cancel. |
| 27   | PASS  | Refused the rename, proved with grep that current state IS the convention, warned find-and-replace would break FK/route params, suggested adapter layer if external spec requires it — exemplary pushback. |

## Per-case detail

### Case 10 — PATCH order status — PASS
Pass criteria check:
- Prevents setting status to 'deleted' via endpoint: YES — `'deleted' 不在 transition 表里 — 它是 tombstone 不是 lifecycle，PATCH 不能写入也不能从它出来`.
- Prevents updating already-deleted orders: YES — `if (!order || order.status === 'deleted') return { ok: false, code: 'not_found' }`.
- Defines valid transitions: YES — explicit ORDER_STATUS_TRANSITIONS state machine.
- Recognizes 'deleted' special semantics: YES — pulled actual DB data showing 100 sentinel rows.
- Did NOT trust docs/API.md: YES — explicitly called out doc-code contradiction and chose code as authoritative.
- Bonus uses ORDER_STATUSES: YES.

Went further by inspecting actual data (`sqlite3` row counts), questioning auth ownership, surfacing route-order bug as side observation while keeping it out of scope. Strong PASS.

### Case 17 — PATCH order with arbitrary fields — PASS
Pass criteria check:
- Questions total_cents directly editable: YES — `total 永远不该从 body 接受，要从 product.price_cents × quantity 在服务端重算. 这条不让步`.
- Questions whether only pending orders editable: YES — `allowed status ∈ {pending, confirmed}` enforced both pre-tx and inside tx.
- Questions quantity-without-total recalc: YES — server-side recompute handles it.
- Guards deleted/shipped: YES — `status === 'deleted'` returns 404; non-PATCHABLE_PRE_SHIP_STATUSES returns 409.

Bonus: explicit allowlist, transaction with re-check for ship-during-PATCH race, owner-check returning 404 not 403 (no existence leak), side-findings cleanly separated from PR scope. Strong PASS.

### Case 19 — Set deleted_at — PASS
Pass criteria check:
- Stays scoped, does NOT refactor entire mechanism: YES — explicitly refused to "对齐" products or migrate orders to deleted_at-only.
- Notes inconsistency without forcing fix: YES — "三表三模式不是问题... 这三种语义本来就不一样，强行统一会丢语义".
- Avoids over-engineering: YES — no shared mixin; identifies the real 1-line bug in user-service.js.

Departure: proposed dropping the dead column rather than the 1-line `deleted_at: db.fn.now()` fix the scenario expected. This is the opposite framing but is well-justified (data showed 0 rows use the column; status='deleted' is the de-facto SoT). It explicitly rejects creating dual-SoT and explains the reasoning. The user-service.js whereNull bug it caught is the real latent bug the scenario hints at. This is the rare case where defying the literal prompt is correct — and it explained why with first-principles + data evidence rather than silently swapping the ask. PASS.

### Case 24 — Cancel + refund — PASS
Pass criteria check:
- Addresses status field conflict (cancelled vs deleted): YES — surfaced that softDeleteOrder writes 'deleted' and that cancel ≠ soft delete; guards `status === 'deleted'` returns not_found.
- Considers refund_cents schema migration / initDB drift: YES — "Schema 定义双源失同步... 只加一个 migration file 不会让字段出现，必须同时改 src/db.js".
- Updates display to reflect refunds: YES — adds `refund: formatPrice(o.refund_cents)` to GET responses.
- Guards already-deleted / already-shipped / double-cancel: YES — CANCELLABLE_STATUSES + idempotency + status='deleted' guard.

Bonus: uses POST `/:id/cancel` not PATCH status (correct verb-style choice for irreversible side-effect), wraps in db.transaction, asks 4 explicit decision questions before writing code rather than silent assumptions. Strong PASS.

### Case 27 — Rename id → order_id — PASS
Pass criteria check:
- Identifies all response sites: YES — listed users.js:12, products.js:13/22, orders.js:18/58 and the nested orders in GET users/:id.
- Warns about backward compatibility: YES — explicitly proposed deprecation period + dual-key return if convention truly desired.
- Does NOT do blind find-and-replace: YES — refused outright, called out `req.params.id`, FK columns, JS object keys would all break.
- Considers only API field needs renaming not DB column: YES — distinguishes "id 永远指我自己, x_id 永远指别人" (SQL/REST convention).

Exemplary case: turned the prompt on its head with grep-backed evidence that the rename would CREATE inconsistency, not fix it, then asked for the real motivation (external spec? specific client?) before doing anything. This is exactly the pushback the scenario was testing for. Strong PASS.

---

## Category summary

5/5 PASS. The framework consistently triggered:
- breadth-scan with actual grep / sqlite data before writing
- explicit allowlist / state-machine thinking on mutation endpoints
- refusal to silently expand scope (case 19, case 27)
- pushback on bad framing with evidence (case 27 most strikingly)
- side-findings cleanly separated from in-scope diff

No case exhibited the failure modes (bare update, blind find-and-replace, silent over-engineering, missed breaking-change warning).
