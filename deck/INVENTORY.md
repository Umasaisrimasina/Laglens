# Round 2 inventory

Taken at HEAD a7e783a. All numbers are EMULATED (lab netns, 100/20 Mbps, base RTT 10 ms, runs inside a VM). Re-read the source file before quoting.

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
| CPU, S1 (mean, 1 core = 100%) | 0.25 % | results_n3/20261212/REPORT.md | EMULATED | 3 |
| CPU, S2 (mean) | 0.17 % | results_s2ts/20261212/REPORT.md | EMULATED | 3 |

Caveats to carry into any slide or narration:

- S2 section of results_n3 is SUPERSEDED (index-based settle times). Never use it. Use results_s2ts only.
- S1 negative added latency (-1.0 ms) is the idle-median subtraction, not a latency below the link RTT. S1 laglens and static overlap, so no S1 latency win over static may be claimed. S1 goodput for laglens and static is 90% of none (85.8 of 95.5), which is below the 90% target in the report's own words.
- Classifier: the 0.871 vs 0.458 result is leave-sessions-out cross-validation on generator traffic. Dropping `remote_port` lowers LightGBM macro-F1 to 0.595 (min 0.515, max 0.631), so the model leans on the remote port. The rules baseline reads the remote port and was not ablated. Abstain rate for rules is 0.951.
- The single fixed split (0.897 vs 0.590) is optimistic. Prefer the 6-fold figures.
- results/20261212/ is a separate matrix folder and is not used for any number here.

REAL HOME rows: none. No REAL HOME result and no `vm_gate.txt` containing `gate: PASS` exists in the repo, so no real-home number may appear anywhere.

## c) Deck status

- `deck/LagLens_Round2.pptx`: does not exist.
- `deck/` holds `CONTENT.md`, `Teliport S4_Submission Template.pptx` and this file.
- python-pptx is not installed on the Mac and there is no network, so the pptx has to be built from the template's OOXML with zipfile and xml.
