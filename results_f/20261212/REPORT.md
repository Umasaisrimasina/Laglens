# Results report: 20261212

Generated 2026-12-13T04:56:41 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### Locator fault bench (EMULATED, N=1 runs, laglens arm only)

| Verdict | Precision | Recall | F1 | Median time to verdict |
|---|---|---|---|---|
| HOME_UPLOADER | n/a | 0.00 | n/a | n/a |
| ISP_PATH | 1.00 | 1.00 | 1.00 | 0.2 s |
| LINE_DOWN | 1.00 | 1.00 | 1.00 | 0.1 s |

A verdict counts if it has the injected kind and arrives from 3 s before the injection to 30 s after it (or the next injection). The clock anchor is the daemon start event, so alignment is approximate.

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | F | 0.44 | 1.57 | 1 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).

## Skipped, failed and future work

Nothing skipped or failed in this folder.

## Results that do not favour us

None found by the automatic checks (targets in docs/04 section 8 and laglens vs other arms). Read the tables above before claiming this.
