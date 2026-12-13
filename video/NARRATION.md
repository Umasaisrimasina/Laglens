# Video narration (2:40)

**These timings replace the original 2:50 plan.** The addendum timings (hook 10, problem 15, solution 15, architecture 10, S1 25, S2 15, montage 30, results 20, production + limits 15, end 5) supersede the first STEP 3 timings. Total 160 s = 2:40, under the 3:00 limit.

Rules: every number comes from a REPORT or summary file, labelled EMULATED (lab netns, 100/20 Mbps, base RTT 10 ms, inside a VM) with N. There is no gated REAL HOME result. The real-home quick test (13 Dec) ran, but its load capture failed (0 Mbps goodput in every run), so it is INCONCLUSIVE: the production segment says so in words, and no real-home number is spoken or shown. Anonymise on screen (D16): synthetic names, token masked. No video file is committed (`video/clips/` is git-ignored).

## Segment map

| # | Segment | Time | Length | Source | Fallback if the clip is missing |
|---|---|---|---|---|---|
| 1 | Hook | 0:00-0:10 | 10 s | C1_real_call_stutter (optional) | slide 1 for 4 s, then first seconds of C_S1_none |
| 2 | Problem | 0:10-0:25 | 15 s | slide 2 | none needed |
| 3 | Solution | 0:25-0:40 | 15 s | slide 3 | none needed |
| 4 | Architecture | 0:40-0:50 | 10 s | slide 4 | none needed |
| 5 | S1 | 0:50-1:15 | 25 s | C_S1_none, C_S1_laglens | REPLAY clip B1 or slide 7 + results table |
| 6 | S2 | 1:15-1:30 | 15 s | C_S2_drop | replay of S2 or slide 8 S2 table |
| 7 | Feature montage | 1:30-2:00 | 30 s | M1 to M6 (six shots of about 5 s) | placeholder caption card |
| 8 | Results | 2:00-2:20 | 20 s | slides 6 + 8 | none needed |
| 9 | Production + limits | 2:20-2:35 | 15 s | slide 10 | none needed |
| 10 | End | 2:35-2:40 | 5 s | closing slide | none needed |

C7_setup_wide is not used in these timings. It is optional B-roll (for example under the problem segment).

## Segments

### 1. Hook (0:00-0:10)

- Source: C1_real_call_stutter (optional, caption "Real home line: the problem, no LagLens"). Fallback: slide 1, then the first seconds of C_S1_none.
- Voice: "One home, one connection. A download starts, and the call freezes."
- Numbers: none.

### 2. Problem (0:10-0:25)

- Source: slide 2.
- Voice: "Big queues add delay. Fixed rules cannot tell what matters. And Wi-Fi is often the bottleneck: 41 of 47 homes in one study."
- Numbers: 41 of 47 homes, arXiv:2311.05499 (cited in `docs/00_SOLUTION.md`; a published measurement, not our result).

### 3. Solution (0:25-0:40)

- Source: slide 3.
- Voice: "LagLens watches every device, recognises activities without reading content, finds where the lag comes from, fixes it there, checks it helped, and undoes it if not."
- Numbers: none.

### 4. Architecture (0:40-0:50)

- Source: slide 4.
- Voice: "It runs on the home gateway: monitor, understand, locate, adapt, verify, explain, with a dashboard on top."
- Numbers: none.

### 5. S1 (0:50-1:15)

- Source: C_S1_none and C_S1_laglens. Fallback: REPLAY clip B1, or slide 7 plus the results table.
- Voice: "A download fills the line's queue. LagLens moves the call to the priority lane and shapes the download. Emulated lab, three runs: the call's added delay is 493 milliseconds with no control, and near zero with LagLens. A static shaper matches it. The cost is goodput: 85.8 against 95.5 megabits."
- Numbers (source `results_n3/20261212/REPORT.md`, EMULATED, N=3): added latency p95 none 493.0 ms, laglens -1.0 ms (idle-median subtraction, so read as "near zero"), static -1.0 ms; goodput none 95.5, static 85.8, laglens 85.8 Mbps. LagLens and static overlap: do not claim an S1 latency win over static.

### 6. S2 (1:15-1:30)

- Source: C_S2_drop. Fallback: replay of S2, or slide 8 S2 table.
- Voice: "The line drops from 100 to 20 megabits. LagLens re-adjusts in 2.0 seconds. The others never settle. Emulated, three runs. Goodput cost: 30.7 against 45.8 for static."
- Numbers (EMULATED, N=3): settle time laglens 2.0 s [2.0 to 2.0], none and static never settled (3 of 3 each), from `results_s2ts/20261212/REPORT.md`. Goodput laglens 30.7, static 45.8 Mbps from `results_s2ts/20261212/emulated/S2/<arm>/run{1,2,3}/summary.json` (`download_goodput_mbps`, 30.7 x3 and 45.8 x3). The S2 section of `results_n3` is superseded and never quoted.

### 7. Feature montage (1:30-2:00)

- Source: M1 to M6, about 5 s each, one caption line per shot. Fallback for any missing shot: the placeholder caption card (no screenshot exists).
- Voice: "Six things it does. It explains a verdict in plain words. It boosts a call for a set time. It learns a correction, with its confidence. It rolls back a fix that does not help. It leaves no trace when reset. And it reports what the hardware can do, with advice for Wi-Fi."
- Numbers: none.

| Shot | Time | Clip | Caption |
|---|---|---|---|
| M1 | 1:30-1:35 | M1_verdict_report | "Located: line is the bottleneck. Plain-language Lag Report." |
| M2 | 1:35-1:40 | M2_boost_countdown_expiry (replay of `fixtures/sample_decisions.jsonl`, its one `intent` event) | "Boost a call for a set time. Replayed decision log (synthetic example); live countdown not recorded." If the replay clip is not made, cut M2 and give its 5 s to M1 and M3 (7.5 s each); the montage stays 30 s. |
| M3 | 1:40-1:45 | M3_class_correction | "Correct a class. Confidence shown." |
| M4 | 1:45-1:50 | M4_rollback_or_safe_mode | "A fix that does not help is rolled back. Safe mode on errors." |
| M5 | 1:50-1:55 | M5_reset_no_trace | "--reset: nothing of ours left (NO_TRACE_OK, caption added in edit)." |
| M6 | 1:55-2:00 | M6_probe_level | "Capability level shown. Wi-Fi: locate and advise (PARTIAL)." |

### 8. Results (2:00-2:20)

- Source: slides 6 and 8. Slide 8 also shows S3 (N=3), F (N=1) and S1v6 (N=1), all EMULATED; they are not in the 20 s voice. If mentioned: S3 is a light-load fairness check with no win over static, the locator missed HOME_UPLOADER (N=1), IPv6 enforcement works in the lab (N=1).
- Voice: "Classifier, emulated generator traffic, six folds: LightGBM macro-F1 0.871, rules 0.458. Without the remote port it falls to 0.595, so it leans on that feature. On S1, LagLens only matches a static shaper, and keeps 89.8 percent of goodput, under our 90 percent target."
- Numbers (`results/ml/report.md`, EMULATED generator traffic, 6 folds, 30 sessions): macro-F1 rules 0.458, LightGBM 0.871, LightGBM with `remote_port` dropped 0.595. S1 line: `results_n3/20261212/REPORT.md`, N=3, laglens and static both about 0 ms added p95 (raw -1.0). Goodput 85.8 / 95.5 = 89.8%, below the 90% target (honest line).

### 9. Production and limits (2:20-2:35)

- Source: slide 10.
- Voice (single honest version, 35 words, 140 wpm limit): "Limits: no scale tests. We also tried a real-home run on a 40 Mbps Airtel line. The gateway worked, but the download load did not register, so it is inconclusive and our numbers stay emulated."
- Real-home facts behind it: gateway came up, routing worked, but goodput was 0.0 Mbps in every run in both arms, so no comparison is possible. Do not show the real-home numbers, do not use the REAL HOME label as a result.
- **OPTIONAL REPLACEMENT, INACTIVE UNTIL VERIFIED:** "Real home, `{{REAL_N}}` runs per arm: added delay p95 was `{{REAL_NONE_ADDED_P95_MED_MS}}` milliseconds with no control and `{{REAL_LAGLENS_ADDED_P95_MED_MS}}` with LagLens. Goodput was `{{REAL_NONE_GOODPUT_MED_MBPS}}` against `{{REAL_LAGLENS_GOODPUT_MED_MBPS}}` megabits." Source: `{{REAL_REPORT_PATH}}` and `{{REAL_SUMMARY_PATH}}`; label `{{REAL_LABEL}}`, date `{{REAL_DATE}}`. Activate this paragraph only after both arms have nonzero WAN goodput, routing evidence is saved, every validity rule in `FINAL_RESULTS_PLACEHOLDERS.md` passes, and every token is resolved. Until then, the active voice above remains unchanged.
- Trimmed to stay in 15 s: the TR-369 sentence (still on slide 10) and the Wi-Fi driver limit (still on slide 10).
- Numbers: none in the active version.

### 10. End (2:35-2:40)

- Source: closing slide.
- Voice: "Team Freaks, GITAM. Thank you."

## Word count and pace check

Limit used: 140 words per minute, so the maximum words per segment is seconds x 140 / 60.

| Segment | Seconds | Words | wpm | Max words |
|---|---|---|---|---|
| Hook | 10 | 11 | 66 | 23 |
| Problem | 15 | 23 | 92 | 35 |
| Solution | 15 | 26 | 104 | 35 |
| Architecture | 10 | 17 | 102 | 23 |
| S1 | 25 | 50 | 120 | 58 |
| S2 | 15 | 27 | 108 | 35 |
| Montage | 30 | 53 | 106 | 70 |
| Results | 20 | 33 | 99 | 46 |
| Production + limits | 15 | 35 | 140 | 35 |
| End | 5 | 5 | 60 | 11 |
| **Total** | **160 (2:40)** | **280** | **105** | **373** |

All segments fit. Words are counted by whitespace in the voice text above, numbers spoken as words count once. Leave pauses at the clip changes; the low pace leaves room for them.
