# P2 · Sense + Brain: specs 02 and 03 in parallel (Thu 11 Dec, early morning, ~1.5–2 h AI)

**Goal:** turn tool outputs into a `Sample`, then estimate line speed, classify flows, locate the bottleneck, and write the Lag Report. All pure Python, tested on fixtures.

## Ready first
- P1 done (`scripts/test.sh` green).
- `fixtures/real_*` from the PC (if missing, tests use the synthetic fixtures; note it).

## Requirements
**Sense** (spec 02, Req 1–8):
- R2.1 The parsers match `fixtures/EXPECTED.md` (tc 4 tins, ping 21.4/None, iw 2 stations with the hog ≈ 97%, conntrack 4 LAN flows incl. IPv6).
- R2.2 `Collector.sample()` gives correct per-interval rates from two fake samples.
- R2.3 A failing source → field None + at most one error event per minute.
- R2.4 Probes are concurrent (no stall).

**Brain** (spec 03, Req 1–7):
- R2.5 Estimator: the 100→20 step converges within 10% of 18 Mbps in ≤ 5 steps; no oscillation > ±10% on a flat trace. **[hard]**
- R2.6 Rule classifier per `docs/02` §5.6; the ML wrapper falls back to rules; corrections are sticky.
- R2.7 Rule locator: all five verdicts on synthetic Samples; emits only on change.
- R2.8 Lag Report: every verdict × outcome gives a sentence with numbers and no leftover placeholders.

## Steps
1. New chat → prompt.
2. Spec 02 Wave A (5 parsers) and spec 03 Wave A (estimator, classifier rules, locator, report) are **all independent**. Run as many in parallel as memory allows. Then 02 Wave B/C and 03 Wave B.
3. **Meanwhile:** buy/collect the USB-C→A adapter or UE300 if going for Topology B (D2). Chase the Wi-Fi lender (D3).

## Kiro prompt
```
Phase P2. Read INDEX.md, HANDOFF.md (top), .kiro/specs/02-sense/* and .kiro/specs/03-brain/*, and
docs/02 §5.4–5.8 and fixtures/EXPECTED.md. Specs 02 and 03 are independent: plan one combined wave
of all their Wave-A tasks, sized by memory pressure. After my "go", run with sub-agents (one per
task), basic tests, review only on failure, commit per task, update tasks/STATUS/INDEX/HANDOFF.
```

## Exit checklist
- [x] R2.1–R2.8 (R2.1 on synthetic fixtures only)
- [x] tag `p2-done`
