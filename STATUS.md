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
- [ ] **P7** Spec 08 Deliverables: SETUP, LICENSES, diagram, deck content + charts (Uma designs the slides by hand)
- [ ] **P8** Video edit (CapCut, both narrate) + final checks + **submit by Sun 13 Dec 18:00 (internal target; official deadline UNVERIFIED)**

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
| S1 added latency p95 (ms) | | | | |
| S2 settle time (s) | | | | |
| S3 Jain / game p95 | | | | |
| Classifier macro-F1 (rules / ML) | | | | |
| CPU % | | | | |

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
