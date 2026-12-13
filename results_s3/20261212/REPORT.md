# Results report: 20261212

Generated 2026-12-13T04:46:58 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### S3 . 3 TVs + game (EMULATED, N=3, median [min to max])

| Arm | Game added latency p95 (ms) | TV goodput each (Mbps) | Jain | Starvation? |
|---|---|---|---|---|
| none (n=3) | 11.7 [11.2 to 12.0] | tv1: 33.5 [33.5 to 33.5], tv2: 33.5 [33.5 to 33.5], tv3: 33.5 [33.5 to 33.5] | 1.000 [1.000 to 1.000] | no |
| static (n=3) | 1.0 [0.9 to 1.8] | tv1: 33.5 [33.5 to 33.5], tv2: 33.5 [33.5 to 33.5], tv3: 33.5 [33.5 to 33.5] | 1.000 [1.000 to 1.000] | no |
| laglens (n=3) | 0.6 [0.5 to 1.6] | tv1: 33.5 [33.5 to 33.5], tv2: 33.5 [33.5 to 33.5], tv3: 33.5 [33.5 to 33.5] | 1.000 [1.000 to 1.000] | no |

Starvation here means any TV below 5% of the mean TV goodput over the whole run (the 5 s duration rule needs per-second goodput, which the run files do not hold).

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | S3 | 0.00 [0.00 to 0.25] | 0.00 [0.00 to 0.85] | 3 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).

## Skipped, failed and future work

Nothing skipped or failed in this folder.

## Results that do not favour us

- S3 game added latency p95 (ms): laglens vs static ranges overlap (laglens 0.5 to 1.6, static 0.9 to 1.8); the median gap is within run-to-run spread.
