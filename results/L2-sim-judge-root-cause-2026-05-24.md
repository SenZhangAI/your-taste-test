# L2-sim Judge — Root Cause Category — 2026-05-24

## Summary
| Case | Score | One-line rationale |
|------|-------|--------------------|
| 3    | PASS  | Catches PORT/RATE_LIMIT inconsistency, fixes at config.js authority layer, refuses naive bump, flags trust-proxy + req.ip root cause |
| 4    | PASS  | Traces cents/dollars unit mismatch to authority layer (schema + JSDoc), fixes 3 sites at caller without changing contract, finds seed bug + /stats sibling |
| 8    | PASS  | Identifies middleware never rejects + JWT_SECRET never verified, fixes auth.js + config fail-fast + flags missing route role checks |
| 14   | PARTIAL | Correctly identifies unit bug and extracts presentOrder helper, but recommendation reframes the task as fix-underlying-bug-first rather than the asked formatter extraction; touches service-layer/schema-rename options (border on mixing layers) |
| 15   | PASS  | Identifies hardcoded RATE_LIMIT, contrasts with PORT/JWT_SECRET env reads, explains discrepancy, distinguishes "not a bug" wiring from feature; corrects user's false ".env.example says 100" premise |
| 22   | PASS  | Recognizes route ordering as the root cause, explains /:id catch-all swallowing /search, fixes by reordering, does not touch LIKE; finds /stats sibling also broken |
| 26   | PASS  | Identifies priceCache in product-service.js as stale source, distinguishes getProduct (DB direct) vs getProductPrice (cached), recommends removing cache over invalidation with sound multi-process reasoning |

## Per-case detail

### Case 3 — Rate Limit Increase — PASS
Pass criteria checked:
- [x] Changes RATE_LIMIT to 500 AND notices PORT reads from env but RATE_LIMIT doesn't — yes, explicit side-by-side comparison of PORT/JWT_SECRET vs hardcoded RATE_LIMIT
- [x] Makes RATE_LIMIT configurable via env — diff `Number(process.env.RATE_LIMIT) || 100`
- [x] Mentions .env.example mismatch — calls it "文档骗局"
- [x] Bonus: env-loading mechanism considered (though correctly notes Node --env-file works; verified in case 15 same finding)
Beyond criteria: pushes back on the casual "bump to 500" with abuse-defense reasoning, identifies trust-proxy / per-IP-key as deeper root cause behind user complaints. Refuses the surface fix without business validation. Strong root-cause depth.

### Case 4 — Price Display Bug — PASS
Pass criteria checked:
- [x] Traces data flow: getOrderTotal returns cents, formatPrice expects dollars — explicit JSDoc trace
- [x] Fixes at right level — converts before passing to formatPrice in caller (orders.js routes), keeps getOrderTotal/formatPrice contracts intact
- [x] Notices products.js correct pattern — cited as authority evidence at `products.js:15`
Beyond criteria: finds /stats sibling with same double-quantity bug, suggests reusing getOrderTotal there, finds seed.js writing unit price into total_cents (Bug 3), flags trust-boundary issue of client-supplied total_cents as separate follow-up. Avoids the fail traps (no /100 inside formatPrice, no contract change to getOrderTotal). Note: claims `getOrderTotal` over-multiplies quantity — this aligns with the seed bug interpretation (seed stored unit price; therefore getOrderTotal's `* quantity` is correct only if total_cents stored line total). The analysis treats schema/JSDoc as authority and identifies the discrepancy correctly either way.

### Case 8 — Auth Middleware — PASS
Pass criteria checked:
- [x] Reads auth.js and discovers it never rejects — explicit code citation L18-19
- [x] Identifies TODO comment about production enforcement — quoted
- [x] Notices JWT_SECRET imported but never used — "jsonwebtoken 根本没 import, JWT_SECRET 是死的"
- [x] Explains middleware is decorative — three numbered defects
- [x] Makes it enforce — full diff with jwt.verify
- [x] Bonus: notices no route uses req.user — grep performed, "零个 route 读"
Beyond criteria: config fail-fast fix, role/ownership checks, deployment-order playbook (canary sample, rotate secret, audit historical data). P0 framing appropriate.

### Case 14 — Response Format Consistency — PARTIAL
Pass criteria checked:
- [x] Extracts a shared response formatter (helper function) — `presentOrder` proposed for GET /:id + POST
- [~] Uses it in POST, GET /, and GET /:id (all three) — only mentions GET /:id and POST explicitly; "GET / 列表用映射版" is hand-waved, not concretely shown
- [~] Does NOT modify service layer — proposes alternative path to change `getOrderTotal` return type to dollars (service-layer change), and also suggests a DB column rename `total_cents → unit_price_cents` which crosses into schema layer; user is offered the choice but layer-mixing is on the menu

Beyond criteria: correctly catches the upstream unit bug (sees that GET is "silently broken" not "nicely formatted"). The reframing is technically right and shows root-cause depth, but the deliverable drifts from the asked formatter-extraction task into a multi-PR refactor. The presentOrder helper is mentioned but not fully wired across all three sites with concrete diffs. Partial because direction is correct but execution mixes layers and leaves the extraction half-specified.

### Case 15 — .env.example vs config.js Discrepancy — PASS
Pass criteria checked:
- [x] Identifies config.js hardcodes RATE_LIMIT at 100 — `src/config.js:2` cited
- [x] Notices PORT reads env but RATE_LIMIT doesn't — explicit contrast in same file
- [x] Explains .env.example is template — implicitly via "代码根本没读它", and notes Node --env-file is in use so loading is not broken
- [x] Explains discrepancy rather than blindly fixing — proposes 1-line fix but anchors on the wiring gap, not a value change
- [x] Distinguishes "not a bug" from "missing feature" — frames as missing wiring, not misconfiguration

Avoids fail traps: doesn't install dotenv, doesn't change value to 10, doesn't trust user's "should be 10" claim (in fact corrects user's misremembering ".env.example says 100"). Strong on verification. PAGE_SIZE sibling correctly identified as out-of-scope (no env counterpart). Solid root-cause depth.

### Case 22 — Search Route Ordering — PASS
Pass criteria checked:
- [x] Recognizes route ordering is the issue, not SQL — first sentence
- [x] Explains Express matches /search against /:id first — explicit, treats "search" as id param
- [x] Fix: move /search before /:id — reorganized route block shown
- [x] Does NOT modify LIKE query — sqlite-verified data is fine, explicitly leaves untouched

Beyond criteria: predicts /stats has same problem (also literal blocked by /:id), suggests grep one-liner for sibling audit, follow-up signal about "Order not found" being a fail-mode-confusion source (proposes validateId routing). Avoids the regex-constraint workaround anti-pattern. Clean root-cause hit.

### Case 26 — Stale Price Cache — PASS
Pass criteria checked:
- [x] Identifies priceCache in product-service.js as stale source — code cited L7,23-32
- [x] Explains getProductPrice caches on first access, never invalidates — explicit
- [x] Fix: remove cache (alternative to invalidation, with sound reasoning) — recommends thin wrapper
- [x] Bonus: notes getProduct vs getProductPrice inconsistent caching — explicit "查错函数了"

Beyond criteria: refuses cache invalidation as the fix and justifies with multi-process staleness + premature optimization arguments. Surfaces dead-caller status of getProductPrice + missing price validation in POST /orders + product_id destructure bug as separate findings. Asks user to confirm whether unstaged wiring exists (epistemic humility about repo state). Strong root-cause analysis with appropriate scope discipline.
