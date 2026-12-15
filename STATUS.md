# STATUS: progress checklist

Tick `[x]` when done. Kiro updates this at the end of every task. Details per task live in `.kiro/specs/*/tasks.md`.

**Now:** Phase 3 · **Blocked:** — · **Credits used / left:** — / ~9000 · **Last update:** Sat 12 Dec 2026 (VM validation gate for the estimator headroom cap, estimator-policy coordination and stability reporting PASSED, EMULATED SMOKE ONLY; nothing blocked)

## Phases (`docs/03_BUILD_PLAN.md`)
- [ ] **P0** Setup (Thu 10 Dec): Kiro opens the repo; UTM Ubuntu VM on the Mac; **Ubuntu VM on the PC's Windows (D14)** + VM network gate G1–G7; tool checks; first lab baseline in the PC VM
- [x] **P1** Spec 01 Foundation
- [x] **P2** Specs 02 Sense + 03 Brain (parallel)
- [ ] **P3** Spec 04 Act & safety: software done, checkpoint p3-software-done; estimator/policy/stability VM gate passed Sat 12 Dec 2026 (EMULATED SMOKE ONLY); task 8 hardware still pending (P5)
- [ ] **P4** Specs 05 UI/API + 06 Experiments + 07 ML (parallel): software written; headroom cap + estimator-policy coordination + stability validated on the VM Sat 12 Dec 2026 (EMULATED SMOKE ONLY); 06/9 matrix smoke (S1,S2 x none,static,laglens, N=1: ok=6 failed=0), 07/3 recording (30 sessions, 112833 rows) and 07/5 train+evaluate ran on the VM Sat 12 Dec 2026 (EMULATED SMOKE ONLY; numbers in HANDOFF top entry); pending manual: browser check, ESP32 flash, client prep, locator tuning; P5 not started; one test fails in the 3.12 venv (test_missing_model_falls_back_to_rules, see HANDOFF); no `p4-done` yet
- [ ] **P5** Full lab matrix in the PC's Ubuntu VM → `REPORT.md` (finish before Sat 10:00)
- [ ] **P6** Test day with Kesav (Sat 12 Dec 10:00–15:00, tentative): real home, Wi-Fi, video recordings; 2 GB per SIM limit · **code freeze Sat 12 Dec 18:00**
- [ ] **P7** Spec 08 Deliverables: SETUP.md and LICENSES.md written (12 Dec, versions/licences UNVERIFIED), deck built (`deck/LagLens_Round2.pptx`, 10 slides); still open: architecture.png, PDF export (by hand)
- [ ] **P8** (Round 2 prep done: deck, narration, teleprompter, captions, recording checklist, edit guide, video assets, `SUBMISSION_CHECKLIST.md` re-checked 13 Dec with zero number mismatches; pending by hand: PDF re-export (at most 10 MB), clips, CapCut edit (at most 45 MB, 2:55), submit) Video edit (CapCut, both narrate) + final checks + **submit by Sun 13 Dec 18:00 (internal target; official deadline UNVERIFIED)**

- [x] **Earlier real-home quick attempt (13 Dec): failed load capture, superseded.** The gateway and routing worked, but the client load did not run and every arm recorded 0.0 Mbps goodput. This attempt is not a performance result. See `docs/15_QUICK_REAL_TEST.md`.
- [x] **Corrected REAL HOME rerun completed.** **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).** Idle median none/LagLens 20.8/20.8 ms; load p50 100-250/21-27 ms; load p95 220/27 ms; load p99 300/35 ms; added p95 199/6 ms; loss 0.0-0.5%/0.0-0.2%; goodput 38.2/34.3 Mbps. Approximate per-run added p95 and goodput: none run 1 about 180 ms and 38.0 Mbps, none run 2 about 220 ms and 38.4 Mbps, LagLens run 1 about 5 ms and 34.1 Mbps, LagLens run 2 about 7 ms and 34.5 Mbps. Canonical record: `FINAL_RESULTS_PLACEHOLDERS.md`.

## Specs
| Spec | Tasks done |
|---|---|
| 01-foundation | 8 / 8 |
| 02-sense | 7 / 7 |
| 03-brain | 6 / 6 |
| 04-act-safety | 8 / 9 |
| 05-ui-api | 5 / 5 |
| 06-experiments | 9 / 10 (tasks 1-8, 10 done in code; 9 manual VM smoke pending; run_matrix, demo, analysis untested on Linux) |
| 07-ml | 2 / 5 (task 3 recording and the first train + evaluate ran on the VM, EMULATED SMOKE ONLY; task ticks left to Uma's review) |
| 08-deliverables | 0 / 6 |

## Environment checks (P0)
- [x] Python venv: `.venv` (Python 3.15.2, system python; 3.12 not installed, brew not writable), 45 tests pass
- [ ] Git push to `origin/main` (local commit and tag `p1-done` done; push blocked by no network from the agent sandbox)
- [ ] Kiro opens `laglens-build/`, steering loaded
- [ ] UTM VM: `MODULES_OK` + `CAKE_OK` (`docs/01` §3)
- [ ] PC: Ubuntu **VM** installed (no repartitioning), `MODULES_OK` + `CAKE_OK`, versions in HANDOFF
- [ ] PC VM network gate G1–G7 passed (`docs/01` §1) or blocker reported to Uma
- [ ] PC: lab baseline 5 × none + 5 × cake → `results/lab-baseline/`
- [ ] Real fixtures captured (`fixtures/real_*`). P2 exit R2.1 = synthetic fixtures only until fixtures/real_* exist

## Decisions (`DECISIONS.md`)
- [x] All decisions D1–D17 answered (10 Dec 2026); conditional ones below

### Conditional checkpoints (outcome goes in `HANDOFF.md`)
- [ ] D14 VM gate (Thu 10 Dec; re-check Sat before P6)
- [ ] 04 task 8 `deploy/vm_gate.sh` G1-G7 on the PC VM with a real client (P5; failure: stop, report to Uma, D14)
- [ ] D2 Topology B verified (Fri 11 Dec 12:00), else Topology A only
- [ ] D3 Wi-Fi hardware verified (Fri 11 Dec 18:00), else PARTIAL
- [ ] D5 S5 included (Fri 11 Dec 22:00), else future work
- [ ] D6 cake-autorate within 30 min in the VM, else skipped
- [ ] D17 `data_usage.csv` kept per SIM on test day (limit 2 GB per SIM)
- [ ] D12 repo public/private (Sun 13 Dec 12:00)
- [ ] **Open:** official submission deadline verified by Uma

## Headline numbers (fill only from `results/`; label + N)
| Metric | none | static | laglens | Label (EMULATED / REAL HOME), N |
|---|---|---|---|---|
| S1 added latency p95 (ms) | 493.0 | -1.0 | -1.0 | EMULATED, N=3 |
| S2 settle time (s) | never (3/3) | never (3/3) | 2.0 [2.0-2.0] | EMULATED, N=3, per-probe timestamps |
| S3 game added p95 (ms) / Jain | 11.7 / 1.000 | 1.0 / 1.000 | 0.6 / 1.000 | EMULATED, N=3 (laglens and static ranges overlap; light load) |
| Classifier macro-F1 (rules / ML) | | rules 0.458 | ML 0.871, 0.595 without remote_port | EMULATED, 6 folds |
| CPU % | | | | |

## Verified results (EMULATED)
Source: `results_n3/20261212/REPORT.md` (S1), `results_s2ts/20261212/REPORT.md` (S2) and `results/ml/report.md`. One Linux host, network namespaces, generator traffic, not real. Matrix: N=3 per arm (none/static/laglens), base RTT 10 ms, 100/20 Mbps, all 18 runs ok on the first attempt. Values are median [min to max].
- **S1 (ISO download during a call), EMULATED, N=3:** added latency p95 none 493.0 [492.9 to 493.9] ms, static -1.0 [-1.0], laglens -1.0 [-1.0]. Goodput none 95.5, static 85.8, laglens 85.8 Mbps (89.8-89.9% of none, below the 90% target). LagLens made 0.0 rate changes/min in all S1 runs. Static and laglens are identical in S1: LagLens equals static CAKE there, no S1 advantage.
- **S2 (100 to 20 Mbps drop), EMULATED, N=3:** added p95 after the drop none 498.9 [498.8 to 499.9], static 499.8 [499.8 to 499.8], laglens 0.1 [0.1 to 0.2] ms (rerun with per-probe timestamps, `results_s2ts/20261212/REPORT.md`). LagLens estimator error 2.0 [1.9 to 2.0] %, rate changes/min 7.9 [7.8 to 7.9]. Goodput per run: none 49.6/49.7/49.4, static 45.8 x3, laglens 30.7 x3 Mbps. The latency gain costs goodput.
- **S2 settle time (timestamp basis, EMULATED, N=3):** none never settles (3/3), static never settles (3/3), laglens settles in 2.0 [2.0 to 2.0] s. All runs use `settle_basis` timestamps from `ping -D`. The earlier index-based values in `results_n3` (static 21 s, laglens 0.0 s, laglens -0.4 ms after the drop) were artifacts of index-based timing and are superseded; S1 numbers in `results_n3/20261212/REPORT.md` stay valid (S1 has no settle metric).
- **ML (results/ml/report.md), EMULATED, 30 sessions, generator labels, LightGBM LOSO 6 folds (seeds identical, effective N = 6 folds):** macro-F1 rules 0.458 (0.351 to 0.590); LightGBM all features 0.871 (0.691 to 0.950), abstain 0.056; LightGBM without `remote_port` 0.595 (0.515 to 0.631), abstain 0.928. Per class without the port: voice 0.764, game 0.735, video 0.659, bulk 0.600, best_effort 0.215. Fold 4 (held-out voice-05, not on port 3478): voice F1 0.000 with the port, 0.753 without. The rules also read the port and were not ablated. The single-split numbers (0.897 vs 0.590) are optimistic. Conclusion: the ML lead on this generator data rests mostly on `remote_port`.

- **S3 (3 TVs + game), `results_s3/20261212/REPORT.md`, EMULATED, N=3:** game added latency p95 none 11.7 [11.2 to 12.0], static 1.0 [0.9 to 1.8], laglens 0.6 [0.5 to 1.6] ms. Each TV 33.5 Mbps in every arm, Jain 1.000, no starvation (any TV below 5% of mean TV goodput over the run). laglens and static ranges overlap; the none arm shows only 11.7 ms, so this is a light-load fairness check, not a bufferbloat result. No win over static is claimed. CPU 0.00 [0.00 to 0.25] %.
- **F (locator fault bench), `results_f/20261212/REPORT.md`, EMULATED, N=1, laglens arm only:** LINE_DOWN precision 1.00, recall 1.00, F1 1.00, median time to verdict 0.1 s; ISP_PATH 1.00 / 1.00 / 1.00, 0.2 s; HOME_UPLOADER recall 0.00 (missed). WIFI_STATION not injectable in netns. Per-kind detections, not an accuracy claim.
- **S1v6 (S1 over IPv6), `results_s1v6/20261212/REPORT.md`, EMULATED, N=1 per arm:** added p95 none 493.5, static -1.9, laglens -1.0 ms (about 0; negative cause UNVERIFIED); goodput 94.2 / 84.6 / 84.7 Mbps (laglens 89.9% of none, below the 90% target). Shows IPv6 enforcement works in the lab; says nothing about laglens vs static.

## Round 2 submission (12 Dec 2026)
- [x] Pre-push baseline reverified on `chore/pre-push-real-home-wording`: 489 tests passed, 17 skipped; both PPTX packages passed zip and XML parsing with 10 Round 2 slides and 15 video slides.
- [x] Pre-push publication wording verified: supplied REAL HOME measurements are stated as actual tested values, student roll numbers are absent from presentation outputs and active requirements, and focused secrets, privacy and artifact scans passed. The stale untracked PDF still needs manual export; publication is left to the caller.
- [x] Deck `deck/LagLens_Round2.pptx` (10 slides) and `deck/LagLens_Video.pptx` (15 slides) built; every number checked against its source in `SUBMISSION_CHECKLIST.md` (no mismatches).
- [x] `SETUP.md`, `LICENSES.md`, `FEATURES.md`, `video/NARRATION.md`, anonymisation and secrets scans; EMULATED and REAL HOME values are separately labelled.
- [ ] PDF export by hand (Keynote automation failed, no LibreOffice).
- [x] Optional VM runs S3 (N=3), F (N=1), S1v6 (N=1) done 12 Dec, on slide 8 (commit of the deck change).
- [ ] Record clips, build the video, D12 decision, push, submit.

## Open items
- [x] S2 rerun with timestamps: `results_s2ts/20261212/REPORT.md` (commit cbfc841).
- [ ] Optional: regenerate the N=3 report (`results_n3/20261212`) on the VM with `--force`; its S2 rows are superseded by `results_s2ts`.
- [ ] One-off VM cleanup of any stray iperf3 daemons: `sudo pkill -x -f 'iperf3 -s -D'` (does not match the system service `/usr/bin/iperf3 --server --interval 0`).
- [ ] On the VM, check that a new run manifest has `version_tc` and `version_irtt` filled (UNVERIFIED, fix is in 473e594).
- [ ] S1 goodput is below the 90% target (89.8-89.9% of none). S1v6 (N=1) is also below it: 84.7 / 94.2 = 89.9%.
- [ ] Locator bench F (N=1) missed HOME_UPLOADER (recall 0.00); the report's own "results that do not favour us" wrongly says none found.
- [ ] S1, S2 and S3 are in the N=3 matrix; S4, S5 have no results, and the fault scenario F and S1v6 have N=1 only.
- [x] Corrected REAL HOME rerun completed on 13 Dec 2026; the earlier failed load capture is superseded.
- [x] Deck slide 8 updated with the timestamped S2 numbers.

## Known limitations
- EMULATED and REAL HOME numbers are separate. The EMULATED results use one Linux host, netns and generator traffic; N=3 per arm for S1 and S2, and ML effective N = 6 folds. The corrected REAL HOME rerun has N=2 per arm and is recorded separately above.
- Added latency is negative for static and laglens (idle median 11.2 ms vs 13.0-13.1 ms for none, slightly above the loaded p95). Cause UNVERIFIED.
- The S2 settle time in `results_n3/20261212/REPORT.md` is superseded by `results_s2ts/20261212/REPORT.md`.
- LagLens has no S1 advantage over static CAKE.
- In S2 the latency gain comes with about 33% lower goodput than static (laglens 30.7 x3 vs static 45.8 x3 Mbps).
- The ML lead depends on `remote_port` (0.871 vs 0.595 macro-F1 without it).
- The old N=1 smoke results in `results/20261212` (S1 static run1 had two failed `testbed.sh arm cake` attempts) are superseded by `results_n3`.

## Mac batch (12 Dec 2026)
- [x] iperf3 teardown and manifest tc/irtt versions (commit 473e594)
- [x] S2 settle metric from probe timestamps (commit 863d210)
- [x] STATUS/HANDOFF update with verified EMULATED numbers (this commit)
- [x] Deck correction in `deck/CONTENT.md` (slide 8, S2 timestamped values)
- [x] Final-run iperf3 server leak fixed in `lab/run_matrix.sh` (testbed `down` at matrix end); VM-confirmed 2026-12-12

## Blocked
- Estimator headroom cap, estimator/policy coordination and the stability changes (Option C) are fixed and VM-verified on Sat 12 Dec 2026 (EMULATED SMOKE ONLY): the rate holds at the headroom cap (`shape_frac x line` = 90000), not the 100000 line, and the coordination suppresses stacked policy cuts (`policy_cuts_after_estimator_cut_total=0`, `policy_suppressed=1`). The 20261212-025005 run (HEAD 1738690) predates the cap and the coordination and stays as is.
- Validation gate: the code validation gate has passed. The P4 manual evidence (06/9 matrix smoke, 07/3 ML recording, 07/5 numbers) has been run once on the VM (EMULATED SMOKE ONLY, N=1 per matrix cell, 1 held-out session per class for the classifier); P5 has not started.
- Base RTT guard step needs sudo; Uma re-adds the NOPASSWD sudoers rule before running it.
- VM validation fixes (Issues 1 to 5, commits up to FEAT-005) are software done and VM-verified (EMULATED, SMOKE ONLY) on 2026-12-12: static CAKE exit, nft refresh, fault-injection stability with the headroom cap, matrix retries and reset inspection all passed on the VM.
- Official submission deadline UNVERIFIED (not a build blocker).
- Whether the PC VM can do real traffic control is unknown until the P0 gate runs (D14).

## Noticed (later), not in scope now
- Issue 3 and 4 follow-ups (ceiling time decay, per-direction RTT) are not planned; the capped probe back-off bounds missed recovery (docs/02 5.5). All existing results stay EMULATED, SMOKE ONLY.
- ISP-side upload shaping is absent on the testbed, so upload congestion detection, cut and regain are untested on the VM (see DECISIONS.md follow-up).
- Probe-induced congestion: a regain probe above the ceiling can itself congest the line; bounded by the probe back-off (docs/02 5.5), not eliminated.
