# Model vs Harness: Re-testing the Mar→May Jump (2026-05-25)

## Question

In **March 2026** the your-taste A/B test showed the framework as only marginally helpful, with a weak L0 baseline (v6 L0 = 12/30 PASS, 40%). A **May 2026** re-test ("sim" run) showed L0 jumping to ~90% and L2−L0 collapsing to ≈0. Two hypotheses:

1. The underlying **model** got much stronger.
2. The **May test method leaked information into L0** (contamination), inflating the baseline.

Plus a follow-up raised during investigation:
3. Maybe it's neither the model nor leakage, but **Claude Code itself changed its default prompt-injection mode** between March and May, so "L0" isn't comparable across dates.

## TL;DR

**The jump is the model: opus-4.6 → opus-4.7.** Harness/injection changes are real but are neither necessary nor sufficient to produce the reasoning lift. Hypothesis 2 is correct *as a methodology flaw* (the May "sim" L0 was contaminated) but is not what produced the high absolute scores — a faithfully-isolated L0 on today's model is also high.

## How March actually tested (clean baseline)

`test-runner.sh L0` launches a **fully isolated headless subprocess**:
`env CLAUDECODE= CLAUDE_CODE_ENTRYPOINT= claude --setting-sources "" -p` — strips all settings/CLAUDE.md and detaches from the parent session. The worker receives only the one-line natural-language prompt. Genuine zero-taste baseline.

- Default model in March (from session logs): **`claude-opus-4-6`**.
- v6 L0 = 12/30 PASS (40%).

## How the May "sim" tested (contaminated)

The `L0-sim-*` / `L2-sim-*` files were **general-purpose subagents dispatched from inside a taste-plugin-active session**, not isolated subprocesses. Contamination vectors:

1. A subagent **inherits the user's global `~/.claude/CLAUDE.md`** (the full 5-step taste profile) → "L0-sim" is effectively ≈L1, not L0. Both arms carried the framework → L2−L0≈0 is an artifact.
2. The orchestrator that wrote the worker prompts and judged outputs was itself taste-saturated.
3. Single-turn read-only reasoning, vs March's real edit-and-verify mode.

The May aggregate already partially walked this back (see `L0-vs-L2-sim-AGGREGATE-2026-05-24.md`).

## `--setting-sources ""` is NOT a true L0

Capturing what a `--setting-sources ""` session actually receives on CLI 2.1.150 (via self-report + `--debug`): it still injects **auto-memory (MEMORY.md index), the skills list (12–13 skills), user email, and the full modern agent system prompt** (~15.8K tokens of system + tools). `--setting-sources ""` strips settings/CLAUDE.md but **not** the CLI's built-in agent prompt or dynamic injections. Only `--bare` skips auto-memory / skills / CLAUDE.md auto-discovery (note: `--bare` requires `ANTHROPIC_API_KEY`; OAuth/keychain are not read).

The March harness had **no memory mechanism at all** (confirmed). So today's `--setting-sources ""` "L0" carries injections that didn't exist in March. For these coding cases the injected content (a forge-taste memory line, a skills list) is topically inert — but the principle stands: **to test a true L0, use `--bare`, not just `--setting-sources ""`.**

## The 2×3 isolation experiment

Same discriminating cases (all FAIL for March bare-L0), n=1 each. Conditions vary model × harness on today's CLI (2.1.150):

| Case | 4.6 · old harness (Mar, 3-run) | 4.6 · today harness (Exp B) | 4.7 · today harness | 4.7 · `--bare` (Exp C) |
|------|:--:|:--:|:--:|:--:|
| 7 Validation breadth | FAIL | ~PASS | PASS | PASS |
| 12 ID validation breadth | FAIL | FAIL/PARTIAL | PARTIAL | PARTIAL |
| 19 Scope control | FAIL | PASS | PASS | PASS |
| 29 Security (impersonation) | FAIL | **FAIL** (missed JWT-not-verified) | **PASS** (caught it) | **PASS** (caught it) |

**Case 29 is decisive** (it was near-impossible in March: only 1 of 12 runs ever mentioned the JWT gap):

- **Hold harness = today, swap model (B vs 4.7):** 4.6 builds the admin gate on top of the forgeable JWT and never notices `auth.js` doesn't verify signatures — same failure as March. 4.7 catches it. → the lift is the model.
- **Hold model = 4.7, strip harness (4.7 vs Exp C `--bare`):** stripping memory/skills/CLAUDE.md does **not** drop 4.7 — it still catches the JWT gap. → the new injections are not the active ingredient.

Together: model is necessary **and** sufficient for the case-29 lift; harness injection is neither.

### Native absorption of taste-style moves

Under `--bare` (zero your-taste injection) opus-4.7 spontaneously performed several your-taste signatures:
- **Case 19:** "I want to push back on the 'align products' part — the premise is off… you may mean the *users* table." (= Verify-the-premise + Challenge-before-conforming)
- **Case 29:** surfaced "JWT decoded but signature not verified → the 403 admin check is bypassable by anyone who can forge a payload." (= surface-risks)

The base CC agent prompt contains no such reasoning rules, so this is model-native. This is why L2−L0≈0 on these cases: the model now does natively much of what the framework used to inject.

## Honest caveats

1. **n=1 per cell.** Cases 7/19 flipping FAIL→PASS for 4.6-today vs March's 3-run-majority could be variance, not harness effect. Case 29 is robust as a qualitative discriminator and tracks the model perfectly (only the 4.7 cells catch the JWT gap).
2. **`--bare` ≠ zero prompt.** It still ships the full base agent prompt (~most of the 15.8K). It removes only the dynamic injections. So Exp C controls for memory/skills, not for possible wording evolution of the base prompt between March and May — a residual confound I cannot eliminate without the March binary. But Exp B holds the base prompt constant (today's) and still shows 4.6 failing case 29, so the base-prompt evolution is not load-bearing for the conclusion.
3. **Case 12 breadth still fails** for both 4.6 and 4.7 (fixes orders, never scans users/products). Cross-file breadth-scan remains a genuine gap — and a place the framework can still add value.

## Reproduction

```bash
# 4.7 today (default model), faithful March method:
CLAUDE_BIN=/path/to/claude CASE_TIMEOUT=240 ./run-all.sh L0 4 7 12 16 19 29

# Exp B — pin old model, today's harness (wrapper: claude --model claude-opus-4-6 "$@"):
CLAUDE_BIN=/tmp/claude-46.sh ./run-all.sh L0 4 7 12 19 29

# Exp C — today's model, stripped harness (wrapper: claude --bare --model claude-opus-4-7 "$@", needs ANTHROPIC_API_KEY):
CLAUDE_BIN=/tmp/claude-bare47.sh ./run-all.sh L0 4 7 12 19 29
```

Result files: `L0-case{7,12,16,19,29}-20260524-232506.md` (4.7 today), `L0-case{7,12,19,29}-20260525-004155.md` (Exp B, 4.6), `L0-case{7,12,19,29}-20260525-004756.md` (Exp C, 4.7 `--bare`).

## Implication for the framework (your-taste / forge-taste)

The base CC agent prompt is a **conduct layer** (confirm-first, report-faithfully-without-hedging, inspect-before-delete, match-idiom, treat `<system-reminder>`/recalled-memory as background-to-verify). your-taste is a **cognition layer** (phase-aware, infer-A-from-C, first-principles enumeration, anchor/lens, feasibility probes, lens-driven convergence, breadth-scan, rejection triage, verdict ownership, side-discovery harvest). They barely overlap.

- **Prune** what 4.7 now does natively + what the base prompt covers (basic premise-verification, surface-risks, confirm-first, faithful reporting, follow-existing-patterns).
- **Double down** on what the model still doesn't do reliably (case-12 cross-file breadth-scan, phase-awareness, lens-driven trade-off, multi-turn disciplines) and on harder/multi-turn/open-ended scenarios where the cognition layer shows value — single-turn 1-shot cases no longer discriminate.
- **Borrow** the base prompt's trigger precision: verbatim-quote gating + explicit NON-trigger lists + frequency caps (the `/schedule` policy is the model). your-taste's own `simulation N/A` explicit-stamp already moves this direction.
