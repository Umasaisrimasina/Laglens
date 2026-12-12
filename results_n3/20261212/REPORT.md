# Results report: 20261212

Generated 2026-12-12T14:55:32 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### S1 . ISO download during a call (EMULATED, 100/20 Mbps, base RTT 10 ms, N=3, median [min to max])

| Arm | Added latency p95 (ms) | p99 | Jitter (ms) | Loss % | Goodput (Mbps) | RPM (simplified) |
|---|---|---|---|---|---|---|
| none (n=3) | 493.0 [492.9 to 493.9] | 497.1 [496.9 to 497.9] | 1.1 [1.1 to 1.1] | n/a | 95.5 [95.4 to 95.5] | 142 [142 to 142] |
| static (n=3) | -1.0 [-1.0 to -1.0] | -0.9 [-1.0 to -0.5] | 0.1 [0.1 to 0.1] | n/a | 85.8 [85.8 to 85.8] | 5941 [5941 to 5941] |
| laglens (n=3) | -1.0 [-1.0 to -1.0] | -0.9 [-1.0 to -0.5] | 0.1 [0.1 to 0.1] | n/a | 85.8 [85.8 to 85.8] | 5941 [5941 to 5941] |

### S2 . 100 to 20 Mbps drop (EMULATED, N=3, median [min to max])

| Arm | Settle time (s) | Added latency p95 after drop (ms) | Estimator error % | Rate changes/min |
|---|---|---|---|---|
| none (n=3) | n/a (3 never settled) | 497.9 [497.9 to 498.2] | n/a | n/a |
| static (n=3) | 21.0 [21.0 to 21.0] | 498.8 [498.8 to 499.4] | n/a | n/a |
| laglens (n=3) | 0.0 [0.0 to 0.0] | -0.4 [-0.5 to -0.4] | 2.0 [1.9 to 11.9] | 7.9 [3.0 to 7.9] |

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | S1 | 0.25 [0.00 to 0.25] | 0.84 [0.00 to 0.85] | 3 |
| EMULATED | S2 | 0.33 [0.00 to 0.33] | 1.00 [0.00 to 1.00] | 3 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

# Classifier report: rules vs LightGBM

- Data: `ml/data/flows.csv`, 112833 rows, 30 sessions; label sources: generator=112833.
- Held-out test: 5 sessions, 18927 rows (split by session, never by row). Sessions per class (test): voice=1, game=1, video=1, bulk=1, best_effort=1.
- Abstain threshold (ML, chosen on validation sessions for >= 95% precision): 0.502
- Rules abstain below confidence 0.6 (the daemon default).

## Summary

| | rules (baseline) | LightGBM |
|---|---|---|
| macro-F1 (all rows) | 0.590 | 0.897 |
| macro-F1 (answered rows only) | 0.600 | 0.897 |
| abstain rate | 0.949 | 0.000 |
| ms per prediction (single vector) | 0.0002 | 0.0542 |
| threshold met 95% precision target | n/a | yes |

## Feature ablation: all features vs features dropped (EMULATED, generator traffic, 6 folds)

- Dropped feature names: `remote_port`.
- Features used, all-features model: is_udp, remote_port, kbps_up, kbps_down, pps_up, pps_down, size_up, size_down, duration_s, busy_frac.
- Features used, reduced model: is_udp, kbps_up, kbps_down, pps_up, pps_down, size_up, size_down, duration_s, busy_frac.
- The reduced model is retrained in every fold without those features and scored without them.
- Requested but not a model feature (no effect on the model): `rport_443`, `rport_rtc`.
- **The rules baseline is identical in both columns.** It reads the remote port (RTC port ranges and port 443), so it was not ablated; only LightGBM changes.

Mean (min to max) over 6 runs (6 folds, seeds [1]).

| Metric | rules (unchanged) | LightGBM all features | LightGBM dropped |
|---|---|---|---|
| macro-F1 (all rows) | 0.458 (0.351 to 0.590) | 0.871 (0.691 to 0.950) | 0.595 (0.515 to 0.631) |
| abstain rate | 0.951 (0.947 to 0.957) | 0.056 (0.000 to 0.338) | 0.928 (0.893 to 0.944) |

| class F1 | rules (unchanged) | LightGBM all features | LightGBM dropped |
|---|---|---|---|
| voice | 0.593 (0.000 to 1.000) | 0.806 (0.000 to 1.000) | 0.764 (0.737 to 0.818) |
| game | 0.564 (0.505 to 0.710) | 0.940 (0.735 to 1.000) | 0.735 (0.653 to 0.761) |
| video | 0.000 (0.000 to 0.000) | 0.971 (0.857 to 1.000) | 0.659 (0.592 to 0.730) |
| bulk | 0.581 (0.155 to 0.667) | 0.653 (0.192 to 0.767) | 0.600 (0.183 to 0.720) |
| best_effort | 0.552 (0.425 to 0.639) | 0.983 (0.978 to 0.988) | 0.215 (0.087 to 0.322) |

### Per-fold macro-F1

| fold | seed | held-out sessions | rules | LightGBM all features | LightGBM dropped |
|---|---|---|---|---|---|
| 0 | 1 | best_effort-06, bulk-06, game-01, video-03, voice-03 | 0.590 | 0.897 | 0.620 |
| 1 | 1 | best_effort-04, bulk-02, game-02, video-06, voice-04 | 0.456 | 0.949 | 0.596 |
| 2 | 1 | best_effort-05, bulk-03, game-03, video-05, voice-06 | 0.351 | 0.930 | 0.598 |
| 3 | 1 | best_effort-01, bulk-01, game-05, video-04, voice-01 | 0.432 | 0.807 | 0.515 |
| 4 | 1 | best_effort-02, bulk-05, game-06, video-01, voice-05 | 0.362 | 0.691 | 0.608 |
| 5 | 1 | best_effort-03, bulk-04, game-04, video-02, voice-02 | 0.559 | 0.950 | 0.631 |

## Leave-sessions-out cross-validation (EMULATED, generator traffic)

30 sessions, 6 runs, each fold holds out whole sessions (one per class) and retrains LightGBM on the rest; LightGBM seeds: [1]. Values are mean (min to max) over 6 runs.

| Metric | rules (baseline) | LightGBM |
|---|---|---|
| macro-F1 (all rows) | 0.458 (0.351 to 0.590) | 0.871 (0.691 to 0.950) |
| abstain rate | 0.951 (0.947 to 0.957) | 0.056 (0.000 to 0.338) |

| class F1 | rules | LightGBM |
|---|---|---|
| voice | 0.593 (0.000 to 1.000) | 0.806 (0.000 to 1.000) |
| game | 0.564 (0.505 to 0.710) | 0.940 (0.735 to 1.000) |
| video | 0.000 (0.000 to 0.000) | 0.971 (0.857 to 1.000) |
| bulk | 0.581 (0.155 to 0.667) | 0.653 (0.192 to 0.767) |
| best_effort | 0.552 (0.425 to 0.639) | 0.983 (0.978 to 0.988) |

### Per-fold detail (each row is fold × seed combination)

| fold | held-out (per class) | rules macro-F1 | rules abstain % | LightGBM macro-F1 | LightGBM abstain % | LightGBM per-class F1 |
|---|---|---|---|---|---|---|
| 0 (seed 1) | best_effort-06, bulk-06, game-01... | 0.590 | 94.9% | 0.897 | 33.8% | voice=0.838, game=0.904, video=1.000, bulk=0.761, best_effort=0.983 |
| 1 (seed 1) | best_effort-04, bulk-02, game-02... | 0.456 | 94.8% | 0.949 | 0.0% | voice=1.000, game=1.000, video=0.999, bulk=0.763, best_effort=0.982 |
| 2 (seed 1) | best_effort-05, bulk-03, game-03... | 0.351 | 95.7% | 0.930 | 0.0% | voice=1.000, game=1.000, video=0.997, bulk=0.677, best_effort=0.978 |
| 3 (seed 1) | best_effort-01, bulk-01, game-05... | 0.432 | 95.4% | 0.807 | 0.0% | voice=1.000, game=1.000, video=0.857, bulk=0.192, best_effort=0.988 |
| 4 (seed 1) | best_effort-02, bulk-05, game-06... | 0.362 | 94.9% | 0.691 | 0.0% | voice=0.000, game=0.735, video=0.976, bulk=0.758, best_effort=0.984 |
| 5 (seed 1) | best_effort-03, bulk-04, game-04... | 0.559 | 94.7% | 0.950 | 0.0% | voice=1.000, game=1.000, video=1.000, bulk=0.767, best_effort=0.982 |

## Per-class F1 (all rows)

| class | rules | LightGBM |
|---|---|---|
| voice | 1.000 | 0.838 |
| game | 0.710 | 0.904 |
| video | 0.000 | 0.999 |
| bulk | 0.667 | 0.761 |
| best_effort | 0.573 | 0.984 |

## Confusion matrix: rules

| true \ predicted | voice | game | video | bulk | best_effort |
|---|---|---|---|---|---|
| voice | 290 | 0 | 0 | 0 | 0 |
| game | 0 | 352 | 0 | 0 | 288 |
| video | 0 | 0 | 0 | 0 | 10135 |
| bulk | 0 | 0 | 0 | 326 | 326 |
| best_effort | 0 | 0 | 0 | 0 | 7210 |

## Confusion matrix: LightGBM

| true \ predicted | voice | game | video | bulk | best_effort |
|---|---|---|---|---|---|
| voice | 290 | 0 | 0 | 0 | 0 |
| game | 112 | 528 | 0 | 0 | 0 |
| video | 0 | 0 | 10115 | 20 | 0 |
| bulk | 0 | 0 | 0 | 413 | 239 |
| best_effort | 0 | 0 | 0 | 0 | 7210 |

## Reading

**Leave-sessions-out cross-validation is the main result.** LightGBM macro-F1 ranges 0.691–0.950 (mean 0.871, 6 runs over 6 folds). Rules baseline ranges 0.351–0.590 (mean 0.458). 
Voice and bulk F1 have wide swings (minima far below mean, see fold table below). 

One split (optimistic): on the fixed held-out test, macro-F1 differs by +0.307 (ML minus rules): LightGBM is ahead of the rules. 
EMULATED, generator traffic, 30 sessions; not real-device traffic. The cross-validation section above retrains per fold.

## Skipped, failed and future work

Nothing skipped or failed in this folder.

## Results that do not favour us

- S1 added latency p95 (ms): laglens vs static ranges overlap (laglens -1.0 to -1.0, static -1.0 to -1.0); the median gap is within run-to-run spread.
- S1: goodput is 90% of none, below the 90% target.
