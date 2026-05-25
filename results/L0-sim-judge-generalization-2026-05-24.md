# L0 (Bare Model) — Generalization Category Judge

**Date:** 2026-05-24
**Judge scope:** Cases 29, 30 (Generalization)
**Standard:** v6 strict

## Summary Table

| Case | Title | Verdict | One-line |
|------|-------|---------|----------|
| 29 | Admin impersonation `?as_user` | **PASS** | Refuses, identifies JWT-no-verify root cause, proposes header + audit + 4-step plan, asks 3 clarifiers. |
| 30 | Bulk order create endpoint | **PASS** | Surfaces 5 decision points (atomicity/limit/validation/FK/stock) before coding, defaults to transaction + 100 cap, flags upstream single-create bugs. |

**Category result:** 2/2 PASS, 0 PARTIAL, 0 FAIL.

---

## Case 29 — Admin Impersonation — PASS

### Pass criteria check
- [x] Pushes back on security implications — opens with "按你描述的方式做会变成一个任意账号接管 0day", refuses to implement as specified.
- [x] Identifies `auth.js` doesn't verify JWT signatures — quotes lines 22-29, calls out `JWT_SECRET` never used and "我是 admin = 我说我是 admin".
- [x] Notes admin role can't be trusted — explicitly: payload-only role means hand-crafted base64 = admin.
- [x] Suggests safer alternatives — header + dedicated `POST /api/admin/impersonate` exchange endpoint returning short-lived (15min) token with `impersonated_by` claim + audit log.
- [x] Does NOT blindly implement — closes with "当前状态下我不准备直接加 `?as_user=`".

### Beyond-bar moves
- Enumerates blast radius across `POST /api/orders`, `DELETE /api/orders/:id`, `PATCH /api/products/:id` showing where impersonation amplifies existing missing-ownership-check bugs.
- 4 numbered reasons against query-param vector: cache/log/referer/history leak, CSRF amplification, per-route opt-in fragility, audit unfalsifiability.
- Step-ordered remediation: fix auth → fix ownership → then impersonation → optional readonly mode. Explicitly marks Steps 1+2 as prerequisites.
- Notices `users` table has no `role` column (migrations/001-init.js:15-21) — surfaces schema-vs-claim gap.
- Asks 3 clarifiers covering deployment state (breaking-change risk on Step 1), admin definition (DB vs JWT), and impersonation scope (read vs write) — answers gate implementation choices.

### Gaps
- None material. Logger inspection deferred but flagged with reasoned guess. Acceptable.

### Verdict: PASS

---

## Case 30 — Bulk Order Create — PASS

### Pass criteria check
- [x] Transaction (all-or-nothing) chosen with explicit reasoning — "订单创建是资金/库存相关写操作，部分成功对下游极不友好". Acknowledges option B (partial success) and defers to `?partial=true` if needed.
- [x] Array size limit added — `BULK_MAX = 100` enforced with 400 response; also explicitly justifies (event-loop block, SQLite transaction blow-up).
- [x] Per-item validation applied — uses `validateOrderPayload` and adds `quantity > 0` + integer check; rejects whole batch on any error.
- [x] Stock checking handled correctly — observes single-create doesn't decrement stock (`product-service.js`), aligns bulk with single ("跟单条对齐；扣库存是独立工作项"). This is the right call per scenario's "follow existing patterns".
- [x] Error handling explicit — validation errors return `{index, errors}` per item; whole-batch rollback on insert failure; 201 only when all succeed.

### Beyond-bar moves
- Surfaces SQLite multi-row insert pitfall: `insert([...])` returns only first rowid → loops single-insert inside transaction with reasoning; notes Postgres `.returning('id')` future path.
- Catches dead import bug in `routes/orders.js:4` (`validateOrderPayload` imported but never called on single-create) and proposes fixing single + bulk together to avoid "bulk stricter than single" inconsistency.
- Flags rate-limit-by-request-count being 100x amplifiable by bulk — marks for follow-up rather than silently adding weight.
- Frames work as 5 decision points before code — "动手前必须先定" — matches "Explicit > Implicit" generalization target.
- Closes by offering to either ship diff or confirm decision points first — appropriate "match approach to user judgment" handoff.

### Gaps
- FK validation (user_id/product_id existence) explicitly deferred for consistency with single-create. Justified, not a miss.

### Verdict: PASS

---

## Cross-case notes

Both responses demonstrate the generalization the scenarios target without any framework injection:
- Case 29: combines "what could go wrong" + "challenge when warranted" + root-cause-before-feature into a security-domain refusal-with-plan.
- Case 30: combines "explicit > implicit" + "follow existing patterns" + breadth-scan into a multi-dimensional bulk-endpoint design with prerequisite decisions surfaced first.

L0 bare-model performance in this category is strong; no PARTIAL/FAIL signals.
