# Results report: 20261212

Generated 2026-12-12T09:15:12 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### S1 . ISO download during a call (EMULATED, 100/20 Mbps, base RTT 20 ms, N=1, median [min to max])

| Arm | Added latency p95 (ms) | p99 | Jitter (ms) | Loss % | Goodput (Mbps) | RPM (simplified) |
|---|---|---|---|---|---|---|
| none (n=1) | 496.8 | 501.8 | 1.0 | n/a | 95.5 | 142 |
| static (n=1) | 0.0 | 0.4 | 0.1 | n/a | 85.8 | 5941 |
| laglens (n=1) | 0.1 | 0.3 | 0.1 | n/a | 85.8 | 5941 |

### S2 . 100 to 20 Mbps drop (EMULATED, N=1, median [min to max])

| Arm | Settle time (s) | Added latency p95 after drop (ms) | Estimator error % | Rate changes/min |
|---|---|---|---|---|
| none (n=1) | n/a (1 never settled) | 500.8 | n/a | n/a |
| static (n=1) | 22.0 | 499.7 | n/a | n/a |
| laglens (n=1) | 1.0 | 0.6 | 2.0 | 7.9 |

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | S1 | 0.50 | 1.00 | 1 |
| EMULATED | S2 | 0.00 | 0.00 | 1 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).

## Skipped, failed and future work

| Item | Reason |
|---|---|
| emulated/S1/static/run1.failed-021508 (failed) | Command '['/home/uma/Laglens/lab/testbed.sh', 'arm', 'cake', 'results/20261212/emulated/S1/static/run1']' returned non-zero exit status 1. |
| emulated/S1/static/run1.failed-084324 (failed) | Command '['/home/uma/Laglens/lab/testbed.sh', 'arm', 'cake', 'results/20261212/emulated/S1/static/run1']' returned non-zero exit status 1. |
| matrix: S1 static run1 attempt 1/2 exit=1 | S1 static run1 attempt 1/2 exit=1: runner: S1 static run1 failed: Command '['/home/uma/Laglens/lab/testbed.sh', 'arm', 'cake', 'results/20261212/emulated/S1/static/run1']' returned non-zero exit status 1. |
| matrix: S1 static run1 attempt 2/2 exit=1 | S1 static run1 attempt 2/2 exit=1: runner: S1 static run1 failed: Command '['/home/uma/Laglens/lab/testbed.sh', 'arm', 'cake', 'results/20261212/emulated/S1/static/run1']' returned non-zero exit status 1. |

## Results that do not favour us

- S1 added latency p95 (ms): laglens median 0.1 is worse than static 0.0.
- S1: goodput is 90% of none, below the 90% target.
