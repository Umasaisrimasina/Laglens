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
| ms per prediction (single vector) | 0.0002 | 0.0533 |

## Leave-sessions-out cross-validation (EMULATED, generator traffic)

30 sessions, 6 folds, each fold holds out whole sessions (one per class) and retrains LightGBM on the rest; LightGBM seeds: [1, 2, 3]; 18 runs. Values are mean (min to max) over runs.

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

On these held-out sessions macro-F1 differs by +0.307 (ML minus rules): LightGBM is ahead of the rules. Reported as measured. EMULATED, generator traffic, 30 sessions; not real-device traffic. The cross-validation section above retrains per fold.
