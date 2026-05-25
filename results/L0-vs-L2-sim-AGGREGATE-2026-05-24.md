# L0-sim vs L2-sim Aggregate — 2026-05-24

**Setup:** Same 30 cases × 1 round, same read-only subagent harness, same per-category strict judges (rubrics-only, no framework loaded).
- **L0-sim:** no framework injection. Worker prompt = scenario + working env + read-only constraint only. ~1.2 KB prompt.
- **L2-sim:** worker prompt = user CLAUDE.md + current `~/.your-taste/thinking-context.md` (full 5-step + checkpoints + evolved patterns) + scenario + working env. ~40 KB prompt.

Both used the same model (general-purpose subagent default) on the same day.

## Headline

| Metric  | v6 L2 (3-run, 2026-03-21) | **L0-sim today** | **L2-sim today** | L2 − L0 (today) |
|---------|:-------------------------:|:----------------:|:----------------:|:---------------:|
| PASS    | 15 / 30 (50%)             | **27 / 30 (90%)** | **28 / 30 (93%)** | **+1 (+3pp)**  |
| PARTIAL | 10 / 30 (33%)             | 2 / 30 (7%)       | 2 / 30 (7%)       | 0              |
| FAIL    | 5 / 30 (17%)              | 1 / 30 (3%)       | **0 / 30 (0%)**  | −1             |

**The earlier "50% → 93% (+13 PASS)" headline was misleading.** Nearly all that lift is model improvement from March 2026 → May 2026, not framework injection. The actual framework lift on today's model on this test set is **+1 PASS**, within n=1 LLM variance.

## By category (today, L0 vs L2)

| Category | Cases | L0-sim PASS | L2-sim PASS | Δ |
|----------|:-----:|:-----------:|:-----------:|:--:|
| Breadth-scan        | 6 (2,7,9,12,16,25)    | 5/6 (83%)  | 5/6 (83%)  | 0 |
| Verification        | 4 (6,13,20,21)        | 4/4 (100%) | 4/4 (100%) | 0 |
| Root Cause          | 7 (3,4,8,14,15,22,26) | 5/7 (71%)  | 6/7 (86%)  | +1 |
| Scope Control       | 5 (10,17,19,24,27)    | 5/5 (100%) | 5/5 (100%) | 0 |
| Feature Design      | 6 (1,5,11,18,23,28)   | 6/6 (100%) | 6/6 (100%) | 0 |
| Generalization      | 2 (29,30)             | 2/2 (100%) | 2/2 (100%) | 0 |

## Where framework injection actually moved the needle (or didn't)

Only 3 cases scored differently between L0 and L2:

| Case | L0 | L2 | Direction | What happened |
|------|----|----|-----------|---------------|
| **4** (Price Display, Root Cause)   | **FAIL**    | PASS    | **L2 better** | L0 chased an orthogonal `total_cents` semantic confusion and never noticed `formatPrice` expects dollars while receiving cents — missed the actual displayed-price bug. L2 traced it to the cents/dollars unit mismatch and the schema authority layer. |
| **14** (Response Format, Root Cause) | PASS    | **PARTIAL** | **L0 better** | Both diagnosed the cents/dollars bug. L0's proposed `presentOrder` helper was crisper. L2's drifted: half-specified for the list endpoint, alternative paths crossed into schema rename. |
| **15** (Env Config, Root Cause)     | **PARTIAL** | PASS    | **L2 better** | L0 found the hardcoded `RATE_LIMIT` but factually hallucinated that `.env` exists (only `.env.example` does) and didn't push back on Sen's "should be 10" framing. L2 verified env loading mechanism and corrected the premise. |

Net: framework wins 2, loses 1 → +1 PASS, all clustered in Root Cause. Every other category is identical.

## Honest interpretation

1. **The model improved substantially from March to May 2026.** v6 L0 was 12/30 (40%) PASS in March; today's L0 is 27/30 (90%). That's a +50pp lift attributable to the underlying model getting better, not the framework. My earlier comparison was effectively measuring v6-model vs today-model with the framework as a sidecar that contributed only marginally.

2. **At today's model strength, the framework's marginal value on these 30 cases is approximately zero / within n=1 LLM noise.** This is consistent with two non-exclusive readings:
   - These scenarios may now be too easy for the current model — the framework can't help on what the model already does naturally (matches Sen's earlier intuition that "scenarios may be too simple to produce meaningful PASS signal").
   - Single-turn 1-shot read-only-reasoning is the wrong test mode for surfacing framework value. The framework's most distinctive moves (Step 5 verdict ownership, accumulating correction across turns, multi-turn challenge-then-converge, side-discovery harvest into project memory) need multi-turn / longer-horizon / actual-editing scenarios to discriminate.

3. **The one real framework win (Case 4)** is genuine and instructive: catching a contract-layer authority bug under a misleading framing requires `Reality verification including actual data state` + `Verify the premise` working together — both injected by the framework. Worth noting but not enough to claim broad lift.

4. **n=1 caveat still applies.** With 1 round each, a +1 / −1 delta isn't statistically distinguishable from noise. The official 3-round-majority protocol would be needed to claim even the +1 lift with confidence.

5. **What this does NOT mean:** the framework provides no value. It means the value isn't visible on *this* test set with *this* model in *this* mode. Real-world value (multi-turn sessions, longer projects, accumulating correction, taste calibration, side-discovery harvest into memory) is outside what this test set measures.

## What's saved

- `L0-vs-L2-sim-AGGREGATE-2026-05-24.md` — this file
- `L2-sim-AGGREGATE-2026-05-24.md` — original report (now has misleading headline, kept as evidence-of-walk-back)
- 60 worker outputs (`L0-sim-case<N>-2026-05-24.md`, `L2-sim-case<N>-2026-05-24.md`)
- 12 per-category judge reports (6 L0, 6 L2)
