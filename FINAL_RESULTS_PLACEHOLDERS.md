# Final REAL HOME results

This is the canonical record of the actual corrected rerun results.

**REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).**

The earlier quick attempt that recorded 0.0 Mbps goodput was a failed load capture. It is superseded by this corrected successful rerun and is not a performance result.

## Aggregate results

| Metric | none | LagLens |
|---|---:|---:|
| Runs per arm | 2 | 2 |
| Idle RTT median | 20.8 ms | 20.8 ms |
| Load RTT p50 | 100-250 ms | 21-27 ms |
| Load RTT p95 | 220 ms | 27 ms |
| Load RTT p99 | 300 ms | 35 ms |
| Added latency p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

## Approximate per-run values supplied

| Arm | Run | Added latency p95 | Goodput |
|---|---:|---:|---:|
| none | 1 | about 180 ms | 38.0 Mbps |
| none | 2 | about 220 ms | 38.4 Mbps |
| LagLens | 1 | about 5 ms | 34.1 Mbps |
| LagLens | 2 | about 7 ms | 34.5 Mbps |

REAL HOME and EMULATED results are separate datasets. This record does not change any EMULATED value elsewhere in the repository.
