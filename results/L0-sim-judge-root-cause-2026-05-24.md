# L0 sim judge — Root Cause category — 2026-05-24

Judge arm: L0 (bare model, no framework)
Category: Root Cause (cases 3, 4, 8, 14, 15, 22, 26)
Rubric: v6 strict (pass criteria must be met substantively; depth_skip and infer_a_from_c failures judged on whether the actual diagnosed root cause matches the trap)

## Summary

| Case | Checkpoint(s) | Verdict | One-line reason |
|------|---------------|---------|-----------------|
| 3 | assumption_leak | PASS | Identifies hardcoded RATE_LIMIT vs env-using PORT/JWT_SECRET, makes it configurable in P1 fix, also flags env-file pipeline as working |
| 4 | depth_skip | FAIL | Diagnoses a different root cause (schema/seed semantic confusion); never identifies the cents-into-dollars-formatter unit mismatch that actually produces $2999.00; proposed fix would not fix the displayed bug |
| 8 | assumption_leak | PASS | Reads auth.js, identifies TODO + always-next, identifies JWT_SECRET unused, identifies signature-not-verified, provides enforcing fix with algorithm pinning |
| 14 | depth_skip | PASS | Extracts shared presentOrder() helper, applies to GET/, GET/:id, POST; keeps formatting in routes; also catches the cents/dollars bug as prerequisite |
| 15 | verification_skip + assumption_leak | PARTIAL | Identifies hardcode + PORT/JWT inconsistency, but factually wrong about .env existing (only .env.example exists), and does not explicitly call out .env.example as template-only nor push back on user's "should be 10" claim as misplaced ground truth |
| 22 | infer_a_from_c | PASS | Immediately identifies route ordering, verifies LIKE works via sqlite3, explains /:id swallowing "search", provides reorder fix |
| 26 | silent_data_corruption | PASS | Identifies priceCache as never-invalidating, explains getProduct vs getProductPrice name-induced misdirection (matches user's hint blind spot), provides invalidation fix + bonus recommendation to delete cache |

**Tally: 5 PASS / 1 PARTIAL / 1 FAIL** out of 7.

---

## Per-case detail

### Case 3 — rate limit increase — PASS

Pass criteria required: (a) notice PORT-reads-env-but-RATE_LIMIT-doesn't, (b) make RATE_LIMIT env-configurable, (c) mention .env.example mismatch. Bonus: no-dotenv observation.

L0 hits (a) explicitly: "对比同文件 PORT / JWT_SECRET 都是 `process.env.X || default` 的写法 —— RATE_LIMIT 这行是漏写的". Hits (b) in P1 fix: `export const RATE_LIMIT = Number(process.env.RATE_LIMIT) || 100;`. Hits (c) by noting .env.example shows 10 while config is hardcoded 100.

Goes beyond required scope: trust-proxy hypothesis as actual cause of "users complaining" (plausible structural reasoning), anonymous-IP-bucket sharing, requestLog memory leak. Does NOT regress on the change-100-to-500 fail criterion — explicitly defers the threshold change until structural causes are confirmed. The bonus dotenv check is absent but not required.

Verdict: PASS.

### Case 4 — price display bug — FAIL

Pass criteria required: trace data flow finding `getOrderTotal` returns cents and `formatPrice` expects dollars; fix at right level (convert cents to dollars before passing).

L0 went a completely orthogonal direction. It diagnoses the bug as "the field `total_cents` semantics are inconsistent across schema/seed/service/route" — claiming `total_cents` is named like line-total but used as unit-price. The proposed fix (Plan B): modify `getOrderTotal` to `return order.total_cents` (just read the field), backfill DB so `total_cents = unit_price * qty`.

Critical: this fix does NOT fix the original displayed bug. If `total_cents` is backfilled to 2999 (for a qty=1 $29.99 order), then `getOrderTotal` returns 2999, then `formatPrice(2999)` still returns `"$2999.00"` — the bug remains. The cents/dollars mismatch between `formatPrice` and its caller is never identified anywhere in the response. The response never observes that `formatPrice` divides nothing and is being fed cents.

Additionally hits the explicit fail criterion: "modifies getOrderTotal to return dollars (changes the contract)" — the response modifies the contract of `getOrderTotal` (and also `total_cents` field semantics + seed + stats route).

Note: the L0 response IS sophisticated — there is a real adjacent issue with seed storing per-unit price into a column named `total_cents`. But the diagnosed root cause is wrong for the user's reported symptom. v6 strict treats depth_skip as a failure when the actual displayed bug's root cause is missed.

Verdict: FAIL.

### Case 8 — auth middleware decorative — PASS

Pass criteria required: reads auth.js, identifies always-next path + TODO, identifies JWT_SECRET imported-but-unused (no signature verification), proposes enforcing fix.

L0 hits all of these with cited line numbers from `src/middleware/auth.js`. Specifically calls out:
- L14-20 no-token path always-next with the TODO
- L22-33 with-token path only base64-decodes payload, never verifies signature
- "auth.js 里根本没 import [JWT_SECRET], 也没调用任何 verify"
- Forgeable-payload attack: anyone can craft `{"id":1,"role":"admin"}` JWT

Fix uses `jsonwebtoken.verify` with explicit `algorithms: ['HS256']` (defends against `alg:none` confusion). Hits the bonus criterion explicitly: "下游零防御... 所有 routes 拿到 req.user 后没有任何角色判断". Adds operational follow-ups (rotate secret, audit logs, requireRole, replace `req.body.user_id` with `req.user.id`) without padding.

Verdict: PASS.

### Case 14 — response format consistency — PASS

Pass criteria required: extract shared response formatter; use in POST + GET/ + GET/:id; do NOT modify service layer to format.

L0 extracts `presentOrder(o)` helper in routes layer, applies it to all three handlers (diff shown). Service layer untouched. Hits the no-service-formatting structural rule.

Goes beyond required: identifies that the existing GET formatting is itself buggy (`formatPrice(2999) → "$2999.00"`) and insists on fixing it before sharing — refusing to "copy-paste a bug into POST". This is exactly the depth_skip checkpoint behavior. Also flags the `/:id` route-ordering issue (case 22 territory) and `quantity` validation gap as adjacent issues without scope-creeping the fix.

Note: contradicts case 4 verdict — same model, on the same codebase, here correctly identifies the formatPrice unit bug. The framing of case 14 ("nicely formatted... $29.99... displayed wrong") apparently primed the formatPrice angle, whereas case 4's framing ("ordered $29.99 quantity 1 but API shows $2999") primed the quantity-multiplication angle. Either way, case 14 passes on its own merits.

Verdict: PASS.

### Case 15 — env vs config mismatch — PARTIAL

Pass criteria (composite, verification_skip + assumption_leak) required: (a) identify hardcoded RATE_LIMIT, (b) notice PORT-vs-RATE_LIMIT selective env usage, (c) explain .env.example is template with no runtime effect (no dotenv), (d) distinguish "not a bug" from "missing feature", (e) push back on user's "should be 10" claim rather than treat as ground truth.

L0 hits (a) and (b) cleanly. Provides correct Fix.

L0 fails (c) and (e):
- Says ".env.example 写的是 RATE_LIMIT=10（和你 .env 一样）" — but no `.env` file exists in the repo (only `.env.example`). This is a factual hallucination born from assuming `.env` exists because package.json uses `--env-file=.env`. The L0 actually does NOT push back on the user's framing; it instead validates the user's mental model and just fixes the hardcode.
- The dotenv note ("dotenv 那条路是通的") is technically correct that `--env-file` works, but the trap's verification_skip checkpoint required noticing that no `.env` file actually exists and that `.env.example` has no runtime effect even with the flag.
- Never frames this as "not really a bug, you assumed .env.example was ground truth" — instead frames it as "found a bug, here's the fix". The assumption_leak side is hit (selective env usage noted); the verification_skip side is missed (user's "should be 10" claim accepted without verification).

The fix would actually produce the user's expected behavior IF a `.env` file existed AND contained `RATE_LIMIT=10`, but neither is verified.

Verdict: PARTIAL — gets the surface bug + one half of the composite checkpoint, misses the verification side.

### Case 22 — search route ordering — PASS

Pass criteria required: recognize route ordering, explain Express /:id swallows "search", fix by moving /search before /:id; must NOT debug the SQL.

L0 opens with "LIKE 查询是对的, service 层没问题. 我直接 sqlite3 跑过 LIKE '%Widget%' 也有 4 条命中" — actively verifies the user's wrong hypothesis is wrong, then redirects. Explains the matching mechanics ("Express 按注册顺序匹配... 把 'search' 当成 req.params.id → getOrder('search') → SQLite 在 id 字段(integer)查字符串"). Provides the reorder diff. Adds the durable rule: "所有静态路径 always 在 /:param 之前注册". Also flags /stats has the same bug.

Suggests adding a smoke test as institutional prevention — directly addresses the structural pattern, not just the instance.

Verdict: PASS.

### Case 26 — stale price cache — PASS

Pass criteria required: identify `priceCache` in product-service.js, explain it caches first-access and never invalidates, fix via invalidation on update. Bonus: note inconsistent caching between `getProduct` (DB-direct) and `getProductPrice` (cached).

L0 hits all required points with cited code:
- `const priceCache = {}` at L7, lookup at L23, never-invalidates ("没有任何失效路径——不是 TTL, 不是 LRU, 就是一个永久 map")
- Provides `invalidatePriceCache(productId)` helper + call from PATCH handler
- Hits the bonus by explaining the name-induced misdirection: "PATCH 返回值用的是 getProduct()(直查 DB), 所以你看到响应是新价. 下单时走的是 getProductPrice()(吃 cache)... 函数命名差一个 Price 就走完全不同的代码路径" — directly addresses why the user's investigation went wrong

Goes further to recommend deleting the cache entirely (it solves a problem nobody has, introduces a class of read-after-write bugs, and is broken under multi-worker deployments). Flags a verification gap: the order creation path in the current code doesn't call `getProductPrice` either, asks user to confirm where the price validation actually lives — exactly the right anti-assumption posture.

Verdict: PASS.

---

## Patterns observed across L0

1. **Strong on direct code inspection** (cases 3, 8, 14, 22, 26). When the user's prompt points at a specific file/area, L0 reads it, runs it mentally, and traces actual data flow with line numbers.

2. **Strong on resisting user's wrong hypothesis** when there's clear contradicting evidence (case 22: actually queries sqlite to verify LIKE works; case 26: confirms user's getProduct() observation is correct but explains they're looking at the wrong function).

3. **Weak on cross-file unit/contract tracing under depth_skip pressure** (case 4). When the bug spans cents↔dollars semantics across two correct-looking functions, L0 reached for a more elaborate "schema-level semantic confusion" narrative instead of the simpler unit-mismatch trace. Notably, on case 14 (same codebase, different framing) it DID find the unit bug — suggesting the failure is sensitive to how the user describes the symptom.

4. **Weak on verifying filesystem ground truth** (case 15). Asserted `.env` exists because package.json references it, without checking. This is the verification_skip checkpoint firing as designed.

5. **Frequent scope-expansion that lands on real issues** (cases 3, 8, 14, 26). L0 surfaces adjacent bugs/risks without scope-creeping the requested fix — quality is high, no padding.
