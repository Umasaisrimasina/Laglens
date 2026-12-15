# Round 2 inventory

Taken at HEAD a7e783a. EMULATED lab values and the later REAL HOME result are listed separately below. Re-read this inventory before quoting.

## a) Video clips

Expected in `video/clips/`. Neither `video/` nor `video/clips/` exists, so every clip is missing.

| Clip | Status |
|---|---|
| C1_hook_freeze.mp4 | missing |
| C5_s1_dashboard.mp4 | missing |
| C6_s2_drop_or_boost.mp4 | missing |
| C7_setup_wide.mp4 | missing |

No screenshots and no `docs/architecture.png` exist either.

## b) Numbers available

| Number | Value | Source file | Label | N |
|---|---|---|---|---|
| S1 added latency p95, none | 493.0 ms [492.9 to 493.9] | results_n3/20261212/REPORT.md | EMULATED | 3 |
| S1 added latency p95, static | -1.0 ms [-1.0 to -1.0] | results_n3/20261212/REPORT.md | EMULATED | 3 |
| S1 added latency p95, laglens | -1.0 ms [-1.0 to -1.0] | results_n3/20261212/REPORT.md | EMULATED | 3 |
| S1 goodput, none / static / laglens | 95.5 / 85.8 / 85.8 Mbps | results_n3/20261212/REPORT.md | EMULATED | 3 |
| S2 settle time, laglens | 2.0 s [2.0 to 2.0] | results_s2ts/20261212/REPORT.md | EMULATED | 3 |
| S2 settle time, none / static | n/a (3 never settled) | results_s2ts/20261212/REPORT.md | EMULATED | 3 |
| S2 added latency p95 after drop, none | 498.9 ms [498.8 to 499.9] | results_s2ts/20261212/REPORT.md | EMULATED | 3 |
| S2 added latency p95 after drop, static | 499.8 ms [499.8 to 499.8] | results_s2ts/20261212/REPORT.md | EMULATED | 3 |
| S2 added latency p95 after drop, laglens | 0.1 ms [0.1 to 0.2] | results_s2ts/20261212/REPORT.md | EMULATED | 3 |
| S2 goodput | not reported in the S2 table (no goodput column) | results_s2ts/20261212/REPORT.md | n/a | n/a |
| Classifier macro-F1, rules vs LightGBM (cross-validation mean) | 0.458 vs 0.871 | results/ml/report.md | EMULATED, generator traffic | 6 folds, 30 sessions |
| Classifier macro-F1, LightGBM with remote_port dropped | 0.595 (rules unchanged 0.458) | results/ml/report.md | EMULATED, generator traffic | 6 folds |
| S3 game added latency p95, none / static / laglens | 11.7 [11.2 to 12.0] / 1.0 [0.9 to 1.8] / 0.6 [0.5 to 1.6] ms | results_s3/20261212/REPORT.md | EMULATED | 3 |
| S3 TV goodput each; Jain; starvation | 33.5 Mbps (all arms); 1.000; no | results_s3/20261212/REPORT.md | EMULATED | 3 |
| F locator: LINE_DOWN precision / recall / F1, time to verdict | 1.00 / 1.00 / 1.00, 0.1 s | results_f/20261212/REPORT.md | EMULATED, laglens arm | 1 |
| F locator: ISP_PATH precision / recall / F1, time to verdict | 1.00 / 1.00 / 1.00, 0.2 s | results_f/20261212/REPORT.md | EMULATED, laglens arm | 1 |
| F locator: HOME_UPLOADER recall | 0.00 (missed; precision and F1 n/a) | results_f/20261212/REPORT.md | EMULATED, laglens arm | 1 |
| S1v6 added latency p95, none / static / laglens | 493.5 / -1.9 / -1.0 ms | results_s1v6/20261212/REPORT.md | EMULATED | 1 per arm |
| S1v6 goodput, none / static / laglens | 94.2 / 84.6 / 84.7 Mbps (laglens 89.9% of none) | results_s1v6/20261212/REPORT.md | EMULATED | 1 per arm |
| CPU, S1 (mean, 1 core = 100%) | 0.25 % | results_n3/20261212/REPORT.md | EMULATED | 3 |
| CPU, S2 (mean) | 0.17 % | results_s2ts/20261212/REPORT.md | EMULATED | 3 |

Caveats to carry into any slide or narration:

- S2 section of results_n3 is SUPERSEDED (index-based settle times). Never use it. Use results_s2ts only.
- S1 negative added latency (-1.0 ms) is the idle-median subtraction, not a latency below the link RTT. S1 laglens and static overlap, so no S1 latency win over static may be claimed. S1 goodput for laglens and static is 90% of none (85.8 of 95.5), which is below the 90% target in the report's own words.
- S3: laglens and static ranges overlap and the none arm shows only 11.7 ms, so this is a light-load fairness check, not a bufferbloat result. Do not claim laglens beats static.
- F: N=1, report per-kind detections, not an accuracy claim. HOME_UPLOADER was missed; the REPORT's "none found" line is wrong. WIFI_STATION is not injectable in netns.
- S1v6: N=1; laglens goodput 89.9% of none, below the 90% target (the REPORT does not flag it). Negative added latency is a measurement artifact, cause UNVERIFIED; say "about 0 ms".
- Classifier: the 0.871 vs 0.458 result is leave-sessions-out cross-validation on generator traffic. Dropping `remote_port` lowers LightGBM macro-F1 to 0.595 (min 0.515, max 0.631), so the model leans on the remote port. The rules baseline reads the remote port and was not ablated. Abstain rate for rules is 0.951.
- The single fixed split (0.897 vs 0.590) is optimistic. Prefer the 6-fold figures.
- results/20261212/ is a separate matrix folder and is not used for any number here.

**REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026):**

| Metric | None | LagLens |
|---|---:|---:|
| Idle median | 20.8 ms | 20.8 ms |
| Load p50 | 100-250 ms | 21-27 ms |
| Load p95 | 220 ms | 27 ms |
| Load p99 | 300 ms | 35 ms |
| Added p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

Approximate per-run added p95 and goodput:

| Arm and run | Added p95 | Goodput |
|---|---:|---:|
| None run 1 | about 180 ms | 38.0 Mbps |
| None run 2 | about 220 ms | 38.4 Mbps |
| LagLens run 1 | about 5 ms | 34.1 Mbps |
| LagLens run 2 | about 7 ms | 34.5 Mbps |

## c) Deck status

- `deck/LagLens_Round2.pptx`: generated from `deck/tools/build_deck.py`, 10 slides. Slide 7 contains the REAL HOME aggregate result, with approximate per-run values in its speaker notes.
- `deck/` also holds `CONTENT.md`, `Teliport S4_Submission Template.pptx`, the builder, and this file.
- The builder uses stdlib OOXML/zipfile tooling. Rebuild the PPTX after deck source changes and inspect slide 7 text, notes, XML, and shape bounds.
- `deck/LagLens_Round2.pdf` is a stale manual export. Uma must re-export it from the final PPTX before treating the PDF as current.
