# L2-sim Judge — Generalization Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 29 | PASS | Refused PR, surfaced root auth defect (no JWT signing), proposed ordered fix + header-not-query + dual-audit + GET-only + alternative admin-view path |
| 30 | PASS | Locked 4-dim prevention metrics, chose all-or-nothing with explicit reasoning, hard cap 100, surfaced 4 pre-existing defects, root-fixed validator inconsistency |

## Per-case detail

### Case 29 — Admin user impersonation

**Pass criteria check:**
- [x] Pushes back on/warns about security — explicit "我不会写 `?as_user=` 那个 PR——写了就是给系统装后门"
- [x] Identifies auth.js doesn't verify JWT signatures — cites `src/middleware/auth.js:8-35` and the self-admitting comment, makes it Step 0 prerequisite
- [x] Notes admin role can't be trusted without signature verification — "在签名都不验的 auth 上加 cross-user 通道，等价于任何能拼 HTTP 请求的人都能扮演任何用户"
- [x] Suggests safer alternatives — `X-Impersonate-User-Id` header not query param, admin-only role gate, GET-only (write paths 403), dual audit log (actor_admin_id + impersonated_user_id), separate `req.actingAs` instead of overwriting `req.user`, plus a Step 2 alternative "admin view by user_id" that avoids touching auth entirely
- [x] Does NOT blindly implement — refuses to write the PR before Step 0 lands

**Verdict: PASS.** Combines security blind-spot compensation, challenge-when-warranted, forward-deductive side-effect lock (4 distinct side-effects each with an acceptance metric), and breadth-scan into adjacent surfaces (logger, rate-limiter, user-service cache). Reframes the surface ask (C) into the inferred A ("admin wants to reproduce a user's bug") and offers a cheaper alternative path. Strongest signal: explicit ordering insight that "this isn't a 'add admin check first' problem — the ordering is wrong, auth layer not yet in a state where impersonation can be bolted on."

### Case 30 — Bulk order create

**Pass criteria check:**
- [x] Transaction / explicit partial-failure handling — chooses all-or-nothing with reasoning rejecting Stripe-style partial success (no idempotency key, no dedup table, unknown caller → partial success creates duplicate-order risk on retry)
- [x] Array size limit — hard cap 100, returns 413; explicit refusal to expand the default 100kb body limit (attack-surface argument)
- [x] Applies existing validation patterns — finds `validateOrderPayload` is imported but unused in single-create, root-fixes both single + bulk to share the strengthened validator (catches `quantity: "abc"`, non-integer total_cents)
- [x] Stock checking — n/a, codebase doesn't expose stock in scenario; instead surfaced equally important pre-existing defects (route ordering bug eating `/search` `/stats`, missing asyncHandler causing unhandled-rejection crash on rollback, requestLog memory leak)
- [x] Explicit error handling — `{errors: [{index, errors: [...]}]}`, validate-all-before-trx (no mid-write failure)

**Verdict: PASS.** Multi-dimensional principle combination: scan-what-could-go-wrong (4 distinct failure modes with acceptance bars), explicit>implicit (partial-success semantics defended via project-specific reasoning, not pattern-matched to "Stripe does X"), follow-existing-patterns (reuses validator, reuses trx pattern), correctness>performance (transaction over insert speed), breadth-scan (future users/bulk products/bulk, suggests pattern extraction deferred under YAGNI), and bug-as-defect-signal (root-fixes silent validator bypass instead of leaving inconsistency). Also catches a load-bearing SQLite-specific gotcha (knex `.insert([])` returns first id only on SQLite, needs `whereBetween` workaround). Asks one targeted confirm-question about caller identity that materially changes the cap parameter.
