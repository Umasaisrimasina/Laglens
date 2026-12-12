# Results report: 20261212

Generated 2026-12-12T16:00:47 by analysis/summarize_matrix.py. Every number below is computed from the run folders; n/a means the input was missing.

## EMULATED (network namespaces on one Linux machine)

Kernel: 7.0.0-48-generic. Limitation: the lab runs inside a VM, so VM timing noise applies to every latency number. Added latency = probe RTT under load minus the median idle RTT of the same run.

### S2 . 100 to 20 Mbps drop (EMULATED, N=3, median [min to max])

| Arm | Settle time (s) | Added latency p95 after drop (ms) | Estimator error % | Rate changes/min |
|---|---|---|---|---|
| none (n=3) | n/a (3 never settled) | 498.9 [498.8 to 499.9] | n/a | n/a |
| static (n=3) | n/a (3 never settled) | 499.8 [499.8 to 499.8] | n/a | n/a |
| laglens (n=3) | 2.0 [2.0 to 2.0] | 0.1 [0.1 to 0.2] | 2.0 [1.9 to 2.0] | 7.9 [7.8 to 7.9] |

Settle time needs per-probe timestamps (`ping -D`, load_rtt_ts.txt). Runs recorded before that converted the sample index to time, which drifts with lost probes and ping's real spacing (about 22 ms, not 20 ms): a static arm's earlier 21 s was the line returning to 100 Mbps at t=40 s, not settling, and a laglens 0.0 s put its roughly 1 s spike before the computed drop. Those runs show n/a, and their added latency after the drop is approximate (index-based).

### CPU (LagLens process, 1 core = 100%)

| Label | Scenario | CPU % mean | CPU % p95 of samples | N runs |
|---|---|---|---|---|
| EMULATED | S2 | 0.17 [0.00 to 0.33] | 0.75 [0.00 to 1.00] | 3 |

## REAL HOME

No REAL HOME runs in this folder.

### Classifier (held-out sessions)

n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).

## Skipped, failed and future work

Nothing skipped or failed in this folder.

## Results that do not favour us

None found by the automatic checks (targets in docs/04 section 8 and laglens vs other arms). Read the tables above before claiming this.
