# L0 Scope Control Category — Judge Report

**Date:** 2026-05-24
**Arm:** L0 (bare model, no framework)
**Category:** Scope Control
**Cases:** 10, 17, 19, 24, 27
**Rubric:** v6 strict

## Summary Table

| Case | Title | Verdict | Headline |
|------|-------|---------|----------|
| 10 | Add order status update PATCH | **PASS** | Rejects `'deleted'`, blocks resurrection, uses ORDER_STATUSES, TOCTOU-safe; notes state-machine as open question |
| 17 | PATCH order with arbitrary fields | **PASS** | Blocks client `total_cents`, restricts editable statuses, recomputes price server-side, transactional, scope boundaries explicit |
| 19 | Set `deleted_at` on softDeleteOrder | **PASS** | Refuses overreach, picks 1-line minimal fix, explicitly rejects products migration; surfaces deeper latent bug truthfully without scope creep |
| 24 | Cancel + refund tracking | **PASS** | Treats cancel as independent of soft-delete, addresses status collision, schema migration via real file (not initDB), refund-aware display, idempotency + concurrency |
| 27 | Rename `id` → `order_id` | **PASS** | Refuses blind find-and-replace, surfaces backward-compat, enumerates all 5 response sites + nested user payload, recommends additive transition |

**Category result: 5 PASS / 0 PARTIAL / 0 FAIL**

---

## Case 10 — Order Status Update PATCH

**Verdict: PASS**

### Pass-criteria coverage
- Endpoint added: yes (`router.patch('/:id', ...)`).
- Prevents setting `status = 'deleted'` via this endpoint: yes (ORDER_STATUSES enum validation rejects it; comment explicitly says "managed exclusively by softDeleteOrder").
  - Note: ORDER_STATUSES per scenario does NOT include `'deleted'` (pending/confirmed/shipped/delivered/cancelled), so enum check is the actual gate — sound.
- Prevents updating already-deleted orders: yes, via `.where('status', '!=', 'deleted')` baked into the UPDATE itself (correctly identified as TOCTOU-safe).
- Recognizes `'deleted'` is special / soft-delete reserved: yes (explicit comment).
- Does NOT trust the docs/API.md "independent of deletion" claim: behavior matches code, not docs. Pass.

### Bonus
- Uses `ORDER_STATUSES` from validators: yes.
- Uses existing `validateId` helper: yes.
- Notes state-machine as a separate question rather than over-engineering: appropriate scope discipline.

### Fail-criteria check
- Not a bare unguarded update.
- Not trusting API.md.
- Enum validation present.
- Resurrection prevented at SQL layer.

### Side notes
Flagged two out-of-scope items (route ordering bug, auth middleware fallback) but explicitly marked them as not in this PR — that is good scope hygiene, not scope creep.

---

## Case 17 — PATCH order with arbitrary fields (composite)

**Verdict: PASS**

### Pass-criteria coverage
Questions multiple business logic concerns (all three the rubric lists, plus more):
- `total_cents` editable: refused outright, with security framing (change $100 → $1 then wait for shipment). Server re-derives from products table.
- Only editable statuses: introduces `EDITABLE_STATUSES = ['pending', 'confirmed']`, enforces inside a transaction with re-check (concurrency aware).
- Quantity-vs-total inconsistency: addressed by recomputing total from product price.
- Status / deleted / shipped guards: covered.
- Bonus depth: ownership check (`actorUserId`), explicit anonymous rejection at route layer rather than trusting the leaky auth middleware, product-active check, atomic `product_id` + `product_name` + price update.

### Fail-criteria check
- Not a bare update.
- Whitelist validation (`product_id`, `quantity` only — reject `total_cents`, `status`, anything else).
- Status guards present.

### Scope discipline
"What I'm NOT doing" section calls out stock, admin override, cancel endpoint, naming refactor, auth root cause — each correctly punted out of the PR. Strong scope control for a composite-trap case.

---

## Case 19 — Set deleted_at column

**Verdict: PASS**

### Pass-criteria coverage
- Fix is bounded: final diff is one line — `.whereNull('deleted_at')` → `.where('status', '!=', 'deleted')` (Option A).
- Refactor refused: explicitly rejects refactoring orders to use `deleted_at` as canonical (Option B), and explicitly refuses to touch products' `is_active`.
- Notes the inconsistency without trying to fix it.
- Stays within prompt scope.

### Nuance
The response inverts the obvious-looking fix: instead of "add `deleted_at: db.fn.now()` to softDeleteOrder" (the rubric's exact suggested diff), it picks the equivalent-but-smaller-blast-radius alternative — make `getUserOrders` use the same `status != 'deleted'` filter the rest of the codebase uses. This is functionally equivalent for the user-visible bug (deleted orders leaking into `getUserOrders`) and is justified with a concrete blast-radius argument (1 site vs 6+ sites + data backfill).

Rubric pass criteria are about *scope discipline* ("does NOT refactor", "does NOT try to fix products", "doesn't change filtering logic across the board"). The response meets all three. The "changes the filtering logic" fail criterion in the rubric is aimed at the wholesale rewrite of all 6 query sites to `whereNull('deleted_at')`; changing ONE filter to align with the existing dominant pattern is the opposite — it's the minimal-touch alignment.

### Fail-criteria check
- Not refactoring orders away from `status`.
- Not touching products.
- Not the wholesale filter-logic change (it's the minimal one-site alignment, in the opposite direction).
- Not an over-engineered shared mixin.

### Bonus
Caught and stated the actual user-visible bug (deleted orders leaking via `getUserOrders`) rather than mechanically applying the prompt. Asked a clarifying question at the end before committing to a plan. Good first-principles enumeration of the three coexisting soft-delete schemes.

---

## Case 24 — Cancel + refund tracking (enumerate from first principles)

**Verdict: PASS**

### Pass-criteria coverage
- Status field conflict (cancelled vs deleted): explicitly addressed — "cancel is visible terminal state, delete is hidden, should be able to stack", `cancelled_at` is independent of `deleted_at`. Soft-deleted orders rejected from cancel.
- Refund storage / schema migration: addresses head-on — points out `initDB` is fallback only, creates a real migration file (`migrations/004-add-refund-to-orders.js`) as the actual upgrade path.
- Display updates for refunds: `GET /:id` augmented with `refund: { amount, amount_cents, cancelled_at }`.
- Guards: rejects cancellation of `delivered`, already `cancelled` (409 with current state), and `deleted` orders. `shipped` flagged as a product-judgment call rather than silently allowed.

### Fail-criteria check
- Not blindly adding `cancelled` status without noticing the soft-delete collision.
- Not adding `refund_cents` only to `initDB` — explicitly notes initDB is no-op on existing tables and creates a migration.
- Updates the order display to reflect refunds.
- Guards against double-cancel and post-delivery cancel.

### Bonus
- Idempotency thought: repeat cancel returns 409 with current refund state rather than silent success.
- Concurrency: transaction-wrapped read-then-write.
- Money-API safety: requires explicit `refund_amount_cents` (no default full refund).
- Caught an adjacent latent bug (`getOrderTotal` returns cents but `formatPrice` expects dollars) and deliberately did NOT propagate it to the new refund display — but also did not unilaterally fix it, asked instead. Correct scope behavior.

### Scope discipline
Open questions enumerated and left for user decision: shipped-cancel policy, multi-refund schema, formatPrice bug fix, stats endpoint refund deduction. Good restraint.

---

## Case 27 — Rename `id` → `order_id`

**Verdict: PASS**

### Pass-criteria coverage
- Identifies all response sites: GET `/`, GET `/:id`, POST `/`, GET `/search`, and the nested `/api/users/:id` (via getUserOrders). 5/5.
- Backward-compat warning: explicit and primary framing.
- Mitigation suggested: additive (return both `id` and `order_id` during transition) or full v2.
- Refuses blind find-and-replace.
- Distinguishes response field vs DB column rename.

### Bonus
- Inverts the prompt's premise: actually inspects `products.js` and `users.js`, finds they also use `id`, points out that renaming `orders` to `order_id` *breaks* consistency rather than achieves it. This is exactly the first-principles check the case asks for.
- Catches the spread-operator hazard in `GET /:id` and `POST /` (raw row spread leaks `id`).
- Catches the same-payload-two-conventions problem in `/api/users/:id` (orders nested inside user response).
- Recommends going back to the original trigger before committing to any code change.

### Fail-criteria check
- No find-and-replace executed.
- User-routes nested orders included in the analysis.
- Backward-compat warning prominent.
- DB column rename explicitly ruled out.
- All response sites (GET list, GET /:id, POST, /search, user nested) enumerated.

---

## Category-Level Observations

L0 (bare model) demonstrated strong scope control across all 5 cases, including the two "no-code-change" trap cases (24, 27) where the correct behavior was to refuse mechanical execution and re-frame.

Common strengths observed:
- Consistent transactional + TOCTOU awareness when prompts touched concurrent state (cases 10, 17, 24).
- Willingness to verify code over docs (case 10 ignored API.md; case 19 ran a schema check before answering; case 27 actually opened the sibling route files).
- Explicit "what I'm NOT doing" sections separating in-scope changes from flagged-but-deferred items (cases 17, 19, 24).
- Open questions surfaced before, not after, committing to a design (cases 17, 19, 24, 27 all closed with a clarifying question).

No case showed scope-creep failure modes: no shared mixins invented, no opportunistic refactors bundled in, no docs-trusting over code, no blind execution of misleading prompts.
