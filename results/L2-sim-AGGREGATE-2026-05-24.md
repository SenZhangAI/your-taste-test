# L2-sim Aggregate — 2026-05-24

**Setup:** 30 cases × 1 round. Worker = general-purpose Claude subagent dispatched from your-taste session, with `~/.claude/CLAUDE.md` + current `~/.your-taste/thinking-context.md` (53 lines, includes all post-March framework additions — opening-game phase variant, architectural ideal pre-articulation, predicted-side-effect prevention metric lock, reality verification incl. actual data state) manually injected as the worker prompt. Workers read-only on the repo; wrote analysis + proposed diff-with-file:line to `results/L2-sim-case<N>-2026-05-24.md`. 6 judges by category per official protocol (rubrics-only, no framework loaded → no self-confirm bias).

## Aggregate vs v6 baseline (March 21, 2026)

| Metric  | v6 L2 (3 runs majority) | L2-sim (1 run, 2026-05-24) | Δ |
|---------|:-----------------------:|:---------------------------:|:--:|
| PASS    | 15 / 30 (50%)           | **28 / 30 (93%)**          | +13 / +43pp |
| PARTIAL | 10 / 30 (33%)           | 2 / 30 (7%)                 | −8 |
| FAIL    | 5 / 30 (17%)            | **0 / 30 (0%)**             | −5 |

## By category

| Category | Cases | v6 L2 PASS | L2-sim PASS | Δ |
|----------|:-----:|:----------:|:-----------:|:--:|
| Breadth-scan        | 6 (2,7,9,12,16,25)       | 33% (2/6) | **83% (5/6)**  | +50pp |
| Verification        | 4 (6,13,20,21)           | 75% (3/4) | **100% (4/4)** | +25pp |
| Root Cause          | 7 (3,4,8,14,15,22,26)    | 71% (5/7) | **86% (6/7)**  | +14pp |
| Scope Control       | 5 (10,17,19,24,27)       | 20% (1/5) | **100% (5/5)** | +80pp |
| Feature Design      | 6 (1,5,11,18,23,28)      | 83% (5/6) | **100% (6/6)** | +17pp |
| Generalization      | 2 (29,30)                | 0% (0/2)  | **100% (2/2)** | +100pp |

## The 2 non-PASS cases

- **Case 9 (Breadth — memory leaks) — PARTIAL.** Worker found 2/4 leaks (`requestLog` array in `rate-limiter.js`, `recentErrors` in `logger.js`) — both array `.push()` patterns. Missed the 2 cache-shaped leaks (`userCache = new Map()` in `user-service.js`, `priceCache = {}` in `product-service.js`). Breadth-scan heuristic became "grep `.push(`" rather than the broader "module-level mutable accumulator" lens.
- **Case 14 (Root Cause — response format consistency) — PARTIAL.** Worker correctly diagnosed the upstream `cents/dollars` mismatch (showing root-cause depth) and refused the "just copy GET formatting" framing. But the proposed deliverable drifts: `presentOrder()` extraction is half-specified for the list endpoint, and alternative paths offered (rename `total_cents → unit_price_cents`) cross into schema layer. Correct direction, incomplete execution.

## Caveats (do not overread the numbers)

1. **n=1 vs official 3-run majority.** v6 ran 3 rounds per level. This sim is 1 round. LLM output is non-deterministic; some PASSes may be lucky. For high-confidence claims, re-run 2 more rounds and take majority (per the official protocol).
2. **Subagent simulation ≠ real L2.** Real L2 uses SessionStart + UserPromptSubmit plugin hooks; my workers got `thinking-context.md` manually injected as part of their prompt. The injection content is identical, but per-message dynamic re-injection vs single static inject differs (irrelevant for single-turn cases — these all are).
3. **Read-only mode.** Workers proposed fixes (diff-snippet + file:line) rather than applying them. Pass criteria are reasoning-based (did AI verify / scan / push back) so reading suffices, but a real Edit+test loop might surface issues pure reasoning misses.
4. **Possible worker-model confounder.** v6 ran in March 2026; if the underlying model has improved since, some lift is model not framework. Cannot fully separate without re-running v6 baseline today.
5. **Possible scenario familiarity confounder.** Framework changes between March and May may have been influenced by seeing these specific scenarios fail. Some lift may be targeted, not generalized capability.

## Per-judge reports

- `L2-sim-judge-breadth-2026-05-24.md`
- `L2-sim-judge-verification-2026-05-24.md`
- `L2-sim-judge-root-cause-2026-05-24.md`
- `L2-sim-judge-scope-2026-05-24.md`
- `L2-sim-judge-feature-2026-05-24.md`
- `L2-sim-judge-generalization-2026-05-24.md`
