# Results report: 20261212

Generated 2026-12-13T06:06:12 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### S1v6 . ISO download during a call over IPv6 (EMULATED, 100/20 Mbps, base RTT 10 ms, N=1, median [min to max])

| Arm | Added latency p95 (ms) | p99 | Jitter (ms) | Loss % | Goodput (Mbps) | RPM (simplified) |
|---|---|---|---|---|---|---|
| none (n=1) | 493.5 | 497.5 | 1.1 | n/a | 94.2 | 142 |
| static (n=1) | -1.9 | 0.1 | 0.1 | n/a | 84.6 | 5941 |
| laglens (n=1) | -1.0 | -1.0 | 0.1 | n/a | 84.7 | 5941 |

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | S1v6 | 0.50 | 1.00 | 1 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).

## Skipped, failed and future work

Nothing skipped or failed in this folder.

## Results that do not favour us

None found by the automatic checks (targets in docs/04 section 8 and laglens vs other arms). Read the tables above before claiming this.
