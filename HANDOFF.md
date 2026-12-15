# HANDOFF: notes between chats and sessions

Kiro adds a **short** entry (3–6 lines) at the end of every task or session, with the **newest on top**. The next chat reads only the top entry. Keep it short to save context.

```
## <date time IST> · <spec>/<task> · <model used: Auto/…>
Done: …
Not done / blocked: …
How to run: …
Results (path, EMULATED/REAL HOME, N): …
Next: …
```

## 2026-12-13 · task-pre-push-real-home-wording/FEAT-002 · Auto
Done: removed stale roll numbers from active presentation sources and checklist requirements; current presentation outputs intentionally omit them.
Verification: supplied REAL HOME values remain labelled as actual N=2 results; full tests, focused scans, PPTX integrity checks, slide counts, hyperlink and PNG checks passed.
Not done: the stale untracked PDF cannot be regenerated here, and no push or pull request was attempted.
Next: the caller handles publication after manually re-exporting the PDF.

## 2026-12-13 · task-pre-push-real-home-wording/FEAT-001 · Auto
Done: created `chore/pre-push-real-home-wording`, preserved unrelated untracked work, and synchronized the generated video deck with its committed builder source.
Verification: 489 tests passed, 17 skipped; both PPTX zip packages and all XML/relationship parts passed; slide counts are 10 and 15.
Not done: no push or pull request was attempted. The caller handles publication after the wording feature is complete.
Next: FEAT-002 checks publication wording and stale roll-number references.

## 2026-12-13 · task-real-home-final-results/FEAT-004 · Auto
Done: independently verified the supplied REAL HOME values across active docs, the ElevenLabs script, deck sources and the rebuilt 10-slide PPTX. EMULATED values remain unchanged.
Verification: 489 tests passed, 17 skipped; PPTX zip and all 102 XML parts passed; slide 7 text, notes and all 17 shape bounds passed; token, stale-claim and unsupported-value scans passed.
Results: slide 7 carries the exact N=2 hardware/date label, every aggregate value, and all four approximate runs in notes.
Next: `deck/LagLens_Round2.pdf` remains the stale 1,665,221-byte manual export. Re-export it from the final PPTX and inspect slides 5, 7, 8 and 10.

## 2026-12-13 · corrected REAL HOME rerun results · Auto
Done: recorded **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)** across current non-deck submission docs. EMULATED values remain separate and unchanged.
Results: idle median none/LagLens 20.8/20.8 ms; load p50 100-250/21-27 ms; p95 220/27 ms; p99 300/35 ms; added p95 199/6 ms; loss 0.0-0.5%/0.0-0.2%; goodput 38.2/34.3 Mbps. Approximate runs: none 180 ms + 38.0 Mbps and 220 ms + 38.4 Mbps; LagLens 5 ms + 34.1 Mbps and 7 ms + 34.5 Mbps.
History: the earlier 0.0 Mbps quick attempt was a failed load capture and is superseded, not a performance result.
Next: FEAT-003 updates the deck builder and generated PPTX; the PDF still needs manual export.

## 2026-12-13 · superseded REAL HOME rerun placeholder setup (historical) · Auto
Historical note: this placeholder state was replaced by the corrected successful rerun results in the entry above. Existing EMULATED values were unchanged.
The template previously held a label, date, N, added p95, goodput and source fields. Those placeholder fields are no longer active.
The earlier 0.0 Mbps attempt remained a failed load capture. It was later superseded by the corrected successful rerun.

## 2026-12-13 · superseded failed real-home quick attempt (historical) · Auto
Historical record of the earlier attempt: it ran end to end but its load capture failed. The gateway came up on the VM (LAN 192.168.77.1/24 on the Honeywell adapter, WAN via the Belkin to Airtel). dnsmasq DHCP failed (port 53 conflict), so the Galaxy Book used static 192.168.77.100/24, gateway .1, DNS 1.1.1.1. tracert hop 1 was 192.168.77.1, ping 1.1.1.1 got 4/4, and `ip route get` confirmed the WAN adapter. The orchestrator ran `none` and `laglens`, N=2, and tore down the daemon cleanly. Goodput was 0.0 Mbps in every run, so this was not a performance result. The corrected successful rerun in the entry above supersedes it.
At that time, a rerun was still needed. The corrected rerun is now complete.

## 2026-12-13 · consistency check and portal checklist (docs only) · Auto
Done: re-checked every number in the pptx slides and notes, NARRATION, TELEPROMPTER, captions and README against the result files: zero mismatches, no real-home number, roll numbers and slide 10 link present. `SUBMISSION_CHECKLIST.md` now has section 1b, the portal limits (PDF at most 10 MB, video at most 50 MB and 3:00) and the portal steps. `video/EDIT_GUIDE.md` and `NARRATION.md` use the real clip and asset names. INDEX, STATUS, docs/06 updated.
Not done (Uma, by hand): re-export the PDF (the one on disk is stale) and check slides 5, 8, 10 for overflow; re-render `video/assets` slides after that; record clips; CapCut edit; D12; push; submit and keep the screenshot.
Note: slide 9 still says the clips are "planned, not recorded"; update it in `deck/tools/build_deck.py` before export if the clips exist.

## 2026-12-12 · optional runs S3, F, S1v6 added to slide 8 and docs · Auto
Done (docs and deck text only, code freeze): slide 8 (and slides 7, 10, 6 wording) in `deck/tools/build_deck.py`, both decks rebuilt (10 and 15 slides), FEATURES, STATUS, SUBMISSION_CHECKLIST, CONTENT, INVENTORY, NARRATION updated.
Results (EMULATED): S3 N=3 `results_s3/20261212/REPORT.md` (game p95 none 11.7, static 1.0, laglens 0.6 ms; overlap, light load); F N=1 `results_f/20261212/REPORT.md` (LINE_DOWN and ISP_PATH 1.00, HOME_UPLOADER missed); S1v6 N=1 `results_s1v6/20261212/REPORT.md` (goodput 89.9% of none).
Not done: PDF export (Uma, by hand), clips, video edit, D12 decision. S4, S5 not measured.

## 2026-12-12 · task-round2-submission/FEAT-005 (final checks) · Auto
Done (docs only): `SUBMISSION_CHECKLIST.md` (slide to number to file to label to N table, zero mismatches; scans; upload list; Uma's by-hand list), `SETUP.md`, `LICENSES.md`, INDEX/STATUS/docs-06 updated. Commits: see `git log` (feat: SETUP and LICENSES, docs: checklist and status).
Not done: PDF export (Uma, by hand), clips, video edit, optional VM runs S3/F/S1v6 (no results, nothing on slide 8), D12 decision.
Review: `docs/14` shows the `2401:4900` Airtel prefix start; slide 10 wording was aligned to slide 7 ("S3 to S5, F, S1v6 not measured") on 12 Dec.

## 2026-12-12 · docs: hardware list updated to the new device set · Auto
Done (docs only): `docs/01` §0a/§0b, `docs/00` §5.1, `docs/04` §1/S4/§9, `docs/12` now list the real devices: no PC, no ESP32-S3, WAN-1 = Kesav's Airtel router (40 Mbps, upload not measured, 4 LAN ports), gateway PROPOSED as the Mac's UTM Ubuntu VM with USB-LAN adapters passed through, Galaxy M35 Airtel SIM optional WAN-2, neighbour's Jio Wi-Fi for management only. S4 marked NOT TESTED. Old PC-based sections kept and marked superseded.
UNVERIFIED: USB passthrough on this M5 (15-minute check pending); laptop Ethernet ports; Airtel upload rate; adapter chipsets. Emulated results used 100/20 Mbps; real runs must use measured Airtel rates.
Next: run the passthrough check, then update the docs to VERIFIED or fall back to bridged mode.

## 2026-12-12 · Mac batch (final-run server leak, timestamped S2 numbers) · Auto
Done (Mac): `lab/run_matrix.sh` now runs `testbed.sh down` once when the matrix ends (EXIT trap, real runs only, not between runs, so no measured window changes). That stops the last run's `iperf3 -s -D` (pidfile `/run/laglens-iperf3-srv.pid`); the system iperf3 service is never touched. Tests added in `tests/test_matrix_shell.py` and `tests/test_p4_review.py`. Final-run leak: fixed in code, VM-CONFIRMED 2026-12-12 (HEAD dd486e9: `sudo ./lab/run_matrix.sh --scenarios S1 --arms none --runs 1 --results results_check` gave ok=1 and `pgrep -af 'iperf3 -s -D'` printed nothing; VM suite 481 OK, 7 skipped). The `--results` root created under sudo was left root-owned; `run_matrix.sh` now hands back directories it created (not pre-existing ones, no symlinks); on the VM check `ls -ld results_n3 results_s2ts` and `sudo chown uma:uma` them if root. S2 numbers now from `results_s2ts/20261212/REPORT.md` (EMULATED, N=3, timestamps): settle none never (3/3), static never (3/3), laglens 2.0 [2.0-2.0] s; added p95 after drop none 498.9, static 499.8, laglens 0.1 ms; goodput none 49.6/49.7/49.4, static 45.8 x3, laglens 30.7 x3 Mbps (about a third below static); estimator error 2.0 [1.9-2.0] %, rate changes/min 7.9 [7.8-7.9]. Old index-based S2 values (static 21 s, laglens 0.0 s, -0.4 ms) are superseded. S1 numbers in `results_n3` stay valid. STATUS.md and deck slide 8 updated.
UNVERIFIED: the new results-root chown on the VM; negative S1 added latency cause.
How to run (VM): `sudo ./lab/run_matrix.sh --scenarios S2 --arms none,static,laglens --runs 1` then `pgrep -af 'iperf3 -s -D'` should print nothing.
Next: S3, S4, S5 N=3.

## 2026-12-12 · task-mac-batch-fixes/FEAT-003 (STATUS/HANDOFF with verified numbers) · Auto
Done (Mac, docs only): commits 473e594 (testbed iperf3 pid-file teardown, manifest tc/irtt versions) and 863d210 (S2 settle from `ping -D` timestamps); STATUS.md now has the verified results, open items and limitations. Numbers (EMULATED, generator traffic): S1 N=3 added p95 none 493.0, static -1.0, laglens -1.0 ms, goodput 95.5/85.8/85.8 Mbps, LagLens equals static CAKE. S2 (superseded by the entry above) N=3 values were index-based and are replaced by `results_s2ts/20261212/REPORT.md`. ML 6-fold LOSO macro-F1 rules 0.458, LightGBM 0.871, 0.595 without `remote_port`.
UNVERIFIED: S2 settle time (old 21.0 s and 0.0 s are index artifacts, now n/a); `version_tc`/`version_irtt` filled on the VM; real `ping -D` format; negative added latency cause.
How to run (VM): `sudo pkill -x -f 'iperf3 -s -D'` ; `sudo ./lab/run_matrix.sh --scenarios S2 --arms none,static,laglens --runs 3` then `python3 analysis/summarize_matrix.py results/<date>` ; `python3 analysis/summarize_matrix.py results_n3/20261212 --force`
Next: run those on the VM, then the deck correction (FEAT-004).

## 2026-12-12 · ml/evaluate.py real grouped LOSO cross-validation (code only, NOT RUN on real data) · Auto
Done (Mac, synthetic data only): the old `multi_seed_eval` re-scored one trained model on the same rows for every seed, so all seeds gave the same value and it was not LOSO. Replaced by `ml.evaluate.loso_eval` (`--loso`, `--multiseed` kept as an alias, `--seeds 1,2,3`): folds hold out one whole session per class (`loso_folds`, folds = sessions in the smallest class), retrain with `ml.train_classifier.train` (new optional `seed` arg) on the rest with one validation session per class for the threshold, then score rules and LightGBM on the held-out sessions. Report section lists mean (min to max) macro-F1, abstain rate and per-class F1 for both, labelled EMULATED, generator traffic, N sessions. The single-split report is unchanged. The earlier text calling 10 ms "one-way" is wrong: it is the emulated base RTT (idle p50 about 10.2 ms).
Not done / UNVERIFIED: not run on `ml/data/flows.csv` (VM only). The LightGBM tests skip on the Mac (system Python lacks lightgbm); fold logic and report text are tested, and the retrain path ran only with a stubbed trainer. Mac suite: 452 tests OK, 10 skipped.
How to run (VM): `.venv-ml/bin/python -m ml.evaluate --loso --seeds 1,2,3`
Next: run on the VM, check the numbers, then cite them.

## 2026-12-12 · P4 manual evidence: 06/9 matrix smoke, 07/3 recording, 07/5 train+evaluate · Auto
Done (ran on the Ubuntu VM, user uma, HEAD 9b495e5 plus uncommitted `ml/record_all.sh`; EMULATED, SMOKE ONLY; numbers are from lab netns traffic, not real). **Matrix smoke:** `run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 1` gave ok=6 failed=0 (N=1 per cell; the earlier failed static run1 was moved to `run1.failed-084324`); `REPORT.md` regenerated with `--force` and `--ml-report`, header says EMULATED. **Recording:** 30 sessions, 6 per class, 112833 rows, all `label_source=generator`; rows per label voice 1707, game 4990, video 58068, bulk 7139, best_effort 40929 (strongly imbalanced); voice/game sessions 01-03 fixed port, 04-06 random port; other classes fixed port. Recorded with the LagLens daemon running in ll-rtr (without it conntrack tracks no flows and `record_flows` writes 0 rows). **Environment:** system Python 3.14.4 has no 3.12, so `.venv-ml` is CPython 3.12.16 made with uv (apt has no python3.12 on Ubuntu 26.04); lightgbm 4.7.0, scikit-learn 1.10.0; `irtt` 0.9.1 installed with apt. **Train/evaluate:** `ml/models/flow_lgbm.{txt,json}`, abstain threshold 0.502, validation macro-F1 0.942; held-out test is only 5 sessions (1 per class, 18927 rows): macro-F1 rules 0.590 vs LightGBM 0.897 (+0.307), abstain rate rules 0.949 vs ML 0.000; per-class F1 rules/ML: voice 1.000/0.838, game 0.710/0.904, video 0.000/0.999, bulk 0.667/0.761, best_effort 0.573/0.984; ML confuses game->voice (112 of 640 rows) and bulk->best_effort (239 of 652). Report: `results/ml/report.md`.
Not done / UNVERIFIED: 1 held-out session per class means these classifier numbers are weak evidence; no REAL HOME data; autorate arm; matrix N=1 only. **Tests (3.12 venv, under sudo): 448 ran, 1 FAILED, 5 skipped.** The failure is `test_classifier.MLFacadeTest.test_missing_model_falls_back_to_rules`: it assumes no model at the default `ml/models/flow_lgbm.txt`, which training has now created, so the test is not isolated (not edited). Other findings, not fixed: `ml.record_flows` prints "rows appended" and exits 0 even when 0 rows were written; generators that `exec` their client (voice) skip the cleanup trap and leave `irtt server` running (4 were killed by hand); `testbed.sh` runs leave `iperf3 -s -D` daemons behind (16 still running, not killed because they were not tied to one run); `ml/data/` (13 MB), `ml/models/` (3.2 MB) and `results/` are not gitignored (`.venv-ml/` is, through the `.gitignore` uv writes inside it); the matrix S1 heading says "base RTT 20 ms" while measured idle RTT was about 10 ms (not investigated).
How to run: bring up the testbed, start `python3 -m laglens --config configs/lab.json --no-dashboard --seconds 6600` inside `ip netns exec ll-rtr`, then `sudo bash ml/record_all.sh` (about 100 min, log `/tmp/record_all.log`); train and evaluate with `.venv-ml/bin/python -m ml.train_classifier|ml.evaluate`.
Next: Uma reviews and commits; decide whether to record more held-out sessions before trusting the ML numbers; fix the test isolation and the 0-row success message.

## 2026-12-12 · VM validation gate items 1-2 (bulk marking, stability anchor) · Auto
Done (VM-verified on the Ubuntu VM, user uma, HEAD 86d9d10, kernel 7.0.0, nft 1.1.6; EMULATED, SMOKE ONLY). Item 1 bulk marking: `nf_conntrack_acct=1` in ll-rtr; `mark_check` BOOST=0 and BOOST=1 both exit 0, `ok:true`, `bulk_elements=4`, `refreshed:true` (the 10.0.1.2 bulk4 element was still present with expires ~59 s after 75-80 s, so the daemon refreshed it), `tick_classes` bulk 4; BOOST=1 queued a boost response and boost4 expires counted 119 -> 34 s. Item 2 stability anchor: 420 s fault run (`LOAD_S=420 STEP_AT=20 STEP_BACK_AT=60`) gave stability.json `anchor_kind=estimator_settled`, `keep_found=false`, `rate_events_total=60`, `rate_sources.policy=0`, `policy_cuts_after_estimator_cut_total=0`, `policy_suppressed=1`, `max_rate_kbit_total=89009`, final_rate 89009 (0.989 of cap 90000), `regain_target` 72000, `time_to_regain_s=73.1`, `upward_events_total=59`; windowed fields cover only 38.8 s / 7 events by design. Load p95 10.6 ms vs idle 10.2 ms, goodput 70.0 Mbps. This confirms the headroom cap (rate holds near `shape_frac x line` = 90000, not the 100000 line) and the estimator-policy coordination (no stacked policy cut, one LINE_DOWN suppressed), with recovery under sustained load in 73.1 s. Earlier VM checks stay verified: `STEP_DIR=up` refuses with exit 1; the base-RTT guard fails with exit 1 and keeps isp_qdisc_start.txt/idle_rtt.txt/manifest (status=failed); no "No such file or directory" noise; after a run the router is left noqueue with 0 ifb and no nft tables; result dirs owned uma:uma. Tests: 445 OK, 7 skipped on the VM (matplotlib, collector lab smoke, lightgbm ML, 4 real_* fixtures).
UNVERIFIED (keep as such): the autorate arm (D6, needs cake-autorate); the upload estimator under simultaneous up+down load (shared-RTT-probe limitation, docs/02 5.5, fix deferred, item 3 not re-run); HOST_BULK and PATH nft refresh in the daemon beyond the MARK (bulk4) and BOOST paths that mark_check exercised; spec 04 task 8 vm_gate G1-G7 on the PC's Ubuntu VM with a real client (deferred to P5, hardware).
Next: P3 software stays at tag `p3-software-done`, task 8 hardware pending P5. P4 manual items (06/9 matrix smoke, 07/3 recording, 07/5 numbers, browser check, ESP32, client prep, locator tuning) and the P5 matrix/ML stay pending.

## 2026-12-12 · task-estimator-headroom-coordination/FEAT-007 (Option C wrap-up) · Auto
Done (software only, VM UNVERIFIED; EMULATED, SMOKE ONLY): estimator cap `line x shape_frac`, `policy_settle_s` 5.0 with `suppressed` events, stability.py single window and regain target 72000, lab harness additions, docs/04 section 10. 436 tests OK, 9 skipped on the Mac.
Why (user-reported from Uma's pasted VM output of `results/20261212-025005-fault-laglens`, HEAD 1738690, before the cap; `results/` is not in this workspace, so not re-checked here): double cuts a1 98345->83906->71320, `time_to_regain_s` 102.1 vs old target 80000, goodput 63.4 Mbps, rate_sources 96/3/0. Not comparable to the new 72000 target.
Not done: all VM checks below. No ISP-side upload shaping (upload congestion untested). The base RTT guard step needs the sudoers rule; Uma re-adds it first. P4 matrix, ML recording and P5 stay stopped until the gate passes.
How to run (Mac, from `laglens-build`): `PATH=.venv/bin:$PATH scripts/test.sh` ; `git log --oneline -8` ; `git push` (Uma runs the push).
How to run (Ubuntu VM, one line each, in this order; all UNVERIFIED until Uma pastes the output):
`cd /home/uma/Laglens && git pull`
`cd /home/uma/Laglens && scripts/test.sh`
`cd /home/uma/Laglens && sudo OUT=results LOAD_S=420 STEP_AT=20 STEP_BACK_AT=60 ./lab/fault_inject.sh`
`cd /home/uma/Laglens && D=$(ls -d results/*-fault-laglens* | tail -1); cat $D/stability.json` (expect regain_target_kbit 72000, rate_sources.policy about 0, status=ok)
`cd /home/uma/Laglens && sudo OUT=results LOAD_DIR=up STEP_DIR=up STEP_TO=10mbit ./lab/fault_inject.sh; echo exit=$?` (expect exit 1, refused)
`cd /home/uma/Laglens && sudo OUT=results LOAD_DIR=both ./lab/fault_inject.sh`
`cd /home/uma/Laglens && D=$(ls -d results/*-fault-laglens* | tail -1); cat $D/stability.json $D/stability_other.json`
`cd /home/uma/Laglens && sudo OUT=results ./lab/mark_check.sh`
`cd /home/uma/Laglens && D=$(ls -d results/*-markcheck-laglens* | tail -1); cat $D/mark_check.json; tail -n 12 $D/mark_samples.txt`
`cd /home/uma/Laglens && sudo OUT=results BOOST=1 ./lab/mark_check.sh`
`cd /home/uma/Laglens && D=$(ls -d results/*-markcheck-laglens* | tail -1); cat $D/boost_response.json $D/boost_samples.txt | tail -n 20`
Base RTT guard (needs the sudoers rule), docs/04 section 10 item 4:
`sudo ip netns exec ll-isp tc qdisc del dev i1 root`
`cd /home/uma/Laglens && sudo OUT=results IDLE_S=3 LOAD_S=30 STEP_AT=5 ./lab/fault_inject.sh; echo exit=$?`
`cd /home/uma/Laglens && D=$(ls -d results/*-fault-laglens* | tail -1); tail -n 3 $D/manifest.txt`
`sudo ./lab/testbed.sh down`
`sudo ./lab/testbed.sh up`
Cleanup checks (set `D` to the run dir first; expected output in docs/04 section 10 item 5):
`grep -rl 'No such file or directory' $D`
`ls -l $D`
`tail -n 20 $D/daemon.log`
`sudo tc -n ll-rtr qdisc show`
`sudo ip -n ll-rtr link show | grep -c ifb`
`sudo ip netns exec ll-rtr nft list tables`
Next: Uma runs the lines above and pastes the output; only then are the VM items marked verified.

## 2026-12-11 · vm-validation-fixes/FEAT-006 review fixes v2 · Auto
Done (software only, VM UNVERIFIED): a failed atomic refresh batch no longer runs the undo (it deleted the old element); the probe also requires kernel >= 6.3 (`uname -r`) for `destroy element`; `run_abort` calls `give_back` so a `router_mode` failure keeps the result dir owned by the invoking user; Linux-gated test for the `destroy=False` recipe added to `tests/test_nft_refresh_linux.py`.
Not done: the fallback recipe and the give_back-after-failure path need the VM (`sudo python3 -m unittest tests.test_nft_refresh_linux -v`, forced `router_mode` failure under sudo).

## 2026-12-11 · vm-validation-fixes/FEAT-006 review fixes · Auto
Done (software only, VM UNVERIFIED): `fault_inject.sh` now fails on iperf3/probe/daemon/stability/summarize errors and writes `status=ok` or `status=failed` (evidence kept). Host actions (HOST_BULK, BOOST, PATH) refresh in one `nft -f` batch like `mark_flows`, so the refresh is atomic for all of them. Probe reads `nft --version`: below 1.0.8 `Capabilities.nft_destroy` is false and refreshes use `add`+`delete`+`add` (logged note, no per-loop errors). Unknown `router_mode` now keeps its EXIT trap so `run bogus` marks the dir failed. docs/02 §6 VM command is one line (`\n` escapes).
Not done: the nft kernel check stays UNVERIFIED (VM commands above unchanged). Recovery bound: step = `interval_s` 1 s, so the worst-case wait after repeated failed probes is `probe_wait_max` 600 steps = 10 min; the `STEP_BACK_AT=90` run must show recovery inside that.

## 2026-12-11 · vm-validation-fixes/FEAT-006 (VM validation fixes wrap-up) · Auto
Done (software done, VM UNVERIFIED; all results stay EMULATED, SMOKE ONLY; no P5, matrix or ML recording started): Issue 1 static CAKE exit: root cause was a false `[[ $mode == autorate ]] && ...` followed by a bare `return`, which leaked status 1 under `set -e`; fixed with `if`/`return 0` plus cleanup trap. Issue 2 nft refresh: `add element` on an existing element is a no-op, so `nft_refresh` now sends `destroy element` + `add element ... timeout` in one `nft -f` (needs nft >= 1.0.8). Issue 5 reliability: unique run dirs, exit status propagation, abort cleanup, `testbed.sh clear`, `run_matrix.sh --retries`.
Issue 3 root cause (premature recovery): the observed down steps (7501, 6751, 6076, ...) equal 0.1*(base-rate), the HOLD drift branch, not the x1.03 increase. The load had ended about 2 s earlier, so the rate drifted back to the stale 90% nominal on an idle line with no capacity memory. Fix: no drift on low demand, a ceiling memory, increases only after clean loaded steps, bounded probes with back-off, `notify_external` for policy cuts. Issue 4 root cause (upload cut to floor): one ping probe per WAN gives one shared RTT fed to both directions; the idle upload (ACKs only, load ~0.08) took the CUSUM snap to the 2000 kbit floor. Fix: direction attribution (`attr_load` 0.25, 10-step hold). Deviation: no time-based ceiling decay (documented in docs/02 5.5). New files: `lab/fault_inject.sh`, `lab/stability.py`, tests `test_stability.py`, `test_fault_inject_shell.py`, `test_matrix_shell.py`.
How to run (VM, one command per line, in this order; PASTE the output; nothing is verified until these pass):
`cd /home/ubuntu/Laglens && git pull`
`cd /home/ubuntu/Laglens && scripts/test.sh 2>&1 | tail -5`
`cd /home/ubuntu/Laglens && bash -n lab/testbed.sh lab/run_matrix.sh lab/demo.sh lab/fault_inject.sh deploy/vm_gate.sh deploy/reset.sh deploy/pc_gateway_setup.sh scripts/test.sh && echo SYNTAX_OK`
`cd /home/ubuntu/Laglens && sudo ./lab/testbed.sh up && sudo env OUT=results ./lab/testbed.sh run cake; echo EXIT=$?; ls results/*-cake/summary.json` (expect EXIT=0 and a summary.json)
`cd /home/ubuntu/Laglens && sudo unshare -n sh -c 'nft add table inet tt && nft "add set inet tt s { type ipv4_addr; flags timeout; timeout 60s; }" && nft add element inet tt s "{ 10.9.9.9 }" && sleep 20 && printf "destroy element inet tt s { 10.9.9.9 }\nadd element inet tt s { 10.9.9.9 timeout 60s }\n" | nft -f - && nft list set inet tt s | tee /dev/stderr | grep -Eq "expires ([0-9]+m)?(5[6-9]|60)s|expires 1m" && echo OK || echo FAIL'` (docs/02 section 6; expect OK)
`cd /home/ubuntu/Laglens && sudo python3 -m unittest tests.test_nft_refresh_linux -v`
`cd /home/ubuntu/Laglens && sudo ./lab/testbed.sh up && sudo OUT=results STEP_BACK_AT=90 ./lab/fault_inject.sh; D=$(ls -d results/*-fault-laglens | tail -1) && cat $D/stability.json` (Issue 3 longer run; expect no upward rate event while load is off; stability.json now uses one window (keep_ts, window_end_ts] with *_total whole-run fields, and the regain target is min(DOWN, DOWN x shape_frac) x 0.8 = 72000 kbit via --cap-kbit)
`cd /home/ubuntu/Laglens && ./lab/run_matrix.sh --dry-run --scenarios S1,S2 --arms none,static,laglens --runs 2 --retries 2` (prints the order only)
`cd /home/ubuntu/Laglens && tc -n ll-rtr qdisc show; sudo ip netns exec ll-rtr nft list tables` (reset inspection: after a reset or `./lab/testbed.sh clear` there should be no `inet laglens` table and no leftover CAKE/IFB qdisc)
Next: Uma runs the lines above and pastes the output; only then are Issues 1 to 5 marked verified. P5 and the older P3/P4 VM items below remain pending.

## 2026-12-11 · vm-validation-fixes/FEAT-002 (nft timeout refresh) · Auto
Done: `C.nft_refresh` emits `destroy element` + `add element ... timeout` (atomic in one `nft -f`; destroy is tolerant of absent elements, nft >= 1.0.8). Used by mark_flows, MARK, HOST_BULK, BOOST, PATH. docs/02 §6 updated. UNVERIFIED on Linux.
How to run (VM): the one-liner in docs/02 §6 (expect `OK`), then `cd /home/ubuntu/Laglens && sudo python3 -m unittest tests.test_nft_refresh_linux -v`.

## 2026-12-11 · vm-validation-fixes/FEAT-001 (static CAKE exits 1) · Auto
Done: `router_mode` in `lab/testbed.sh` now uses explicit `if` and `return 0` (the old `[[ ]] && start_autorate; return` leaked status 1 under `set -e`); `router_clear` plus an EXIT trap remove partial qdisc/IFB setup on failure. Mac stub tests in `tests/test_testbed_shell.py` pass. UNVERIFIED on Linux.
How to run (VM): `cd /home/ubuntu/Laglens && sudo env OUT=results bash ./lab/testbed.sh run cake` (EMULATED, SMOKE ONLY; expect exit 0 and a summary.json).

## 2026-12-11 · p3-close-p4-build/FEAT-008 (P4 software wrap-up, manual list) · Auto
Done: P4 code for specs 05, 06 (tasks 1-8, 10) and 07 (tasks 1, 2; task 4 code written, unticked until data exists) is written and unit-tested on the Mac. Nothing below has run on Linux or hardware. Manual tasks (06/9, 07/3, 07/5 numbers) stay unticked, `p4-done` is NOT created, 06/9 and 07/3 evidence is pending.
Not done: items 1-5 below. The checklist item "tune locator 300 s baseline" needs real traces (pending, after 07/3 and the matrix). P3 review items 1-2 and the nft timeout check are also pending.
How to run (VM, one command per line, in this order; paste back the output named after "PASTE"):

**A. Sync and tests** (PASTE: last 5 lines of each)
`cd ~/Laglens && git pull`
`cd ~/Laglens && scripts/test.sh 2>&1 | tail -5`
`cd ~/Laglens && bash -n lab/testbed.sh lab/run_matrix.sh lab/demo.sh deploy/vm_gate.sh && echo SYNTAX_OK`

**B. P3 evidence on a kernel** (review 2026-12-11-120000 issues 1-2 plus the nft timeout check)
`cd ~/Laglens && sudo ./lab/testbed.sh up`
`cd ~/Laglens && sudo OUT=results ./lab/testbed.sh run cake` (PASTE: the summary line; this is the static-CAKE arm, same rates)
`cd ~/Laglens && (sudo OUT=results ./lab/testbed.sh run laglens & sleep 25; sudo ./lab/testbed.sh step 20mbit; wait)` (fault-injected: the ISP rate drops mid-load)
`cd ~/Laglens && D=$(ls -d results/*-laglens | tail -1) && grep -o '"type": "[a-z_]*"' $D/decisions.jsonl | sort | uniq -c` (PASTE: expect verdict, action and verify events, no error)
`cd ~/Laglens && D=$(ls -d results/*-laglens | tail -1) && tail -20 $D/daemon.log && tc -n ll-rtr qdisc show && sudo ip netns exec ll-rtr nft list tables` (PASTE: the reset left no `inet laglens` table)
`cd ~/Laglens && sudo ip netns exec ll-rtr bash -c 'nft add table inet tt; nft "add set inet tt s { type ipv4_addr; flags timeout; timeout 60s; }"; nft add element inet tt s { 10.9.9.9 }; sleep 20; nft add element inet tt s { 10.9.9.9 }; nft list set inet tt s; nft delete table inet tt'` (PASTE: if `expires` is near 60s the re-add refreshes the timeout; near 40s it does not)

**C. 06/9 smoke, S1 and S2 once per arm** (PASTE: the printed summary and `results/<date>/matrix_failures.txt` and `results/<date>/skipped.txt` if they exist)
`cd ~/Laglens && ./lab/run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 1 --dry-run`
`cd ~/Laglens && sudo ./lab/run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 1`
`cd ~/Laglens && python3 analysis/summarize_matrix.py results/$(date +%Y%m%d)` (PASTE: the first 40 lines of REPORT.md)

**D. 07/3 recording, 6 sessions per class (3 fixed port, 3 random), 3 min each, about 1.5 h** (the testbed from B must still be up; PASTE: `wc -l ml/data/flows.csv`)
`cd ~/Laglens && sudo bash -c 'for c in voice game video bulk best_effort; do for i in 1 2 3 4 5 6; do m=fixed; [ $i -gt 3 ] && m=random; ml/generators/$c.sh 190 $m & sleep 3; ip netns exec ll-rtr env PYTHONPATH=$PWD python3 -m ml.record_flows --config configs/lab.json --label $c --session $c-$i --minutes 3; wait; done; done'`
`cd ~/Laglens && python3 -c "import csv,collections;r=list(csv.DictReader(open('ml/data/flows.csv')));print(collections.Counter((x['label'],x['session_id']) for x in r))"` (PASTE: rows per class and session)

**E. Training and evaluation** (needs Python 3.12; PASTE: `results/ml/report.md`)
`cd ~/Laglens && python3.12 -m venv .venv-ml && .venv-ml/bin/pip install -r requirements-ml.txt`
`cd ~/Laglens && .venv-ml/bin/python -m ml.train_classifier --data ml/data/flows.csv --out ml/models`
`cd ~/Laglens && .venv-ml/bin/python -m ml.evaluate --data ml/data/flows.csv --model ml/models/flow_lgbm.json --out results/ml/report.md`
`cd ~/Laglens && cat results/ml/report.md`
`cd ~/Laglens && sudo ./lab/testbed.sh down`

**Non-VM manual items (Mac / people):**
1. Flash the ESP32 sketch `clients/esp32_slow_station` from the Mac (copy `secrets.example.h` to `secrets.h`; it is git-ignored).
2. View the dashboard in a browser: `python -m laglens --replay fixtures/sample_decisions.jsonl` then open http://127.0.0.1:8080 (check layout against `docs/10_UI_STYLE.md`).
3. Prepare client devices per `docs/12` section 2 (Windows laptops need iperf3 and irtt); message Kesav or install on test day.
4. Locator 300 s baseline tuning needs real traces (pending, after D and the P5 matrix).
Next: user runs A-E and pastes output; then tick 06/9 and 07/3, fill 07/5 numbers, tune the locator, and only then tag `p4-done`.

## 2026-12-11 · FEAT-011 (P4 review v2 fixes) · Auto
`testbed.sh arm laglens` writes `daemon.pid` in the run dir; new `testbed.sh disarm DIR` (SIGTERM, wait) and `alive DIR`; the runner checks the daemon is alive at `collect`, then disarms it, and always disarms in `cleanup`. Rate changes are counted from `rate` events only. Manual `arm`/`run` usage is unchanged (`arm MODE DIR [SECS]`). `run laglens` also removes `daemon.pid` once the daemon has exited. Justified: `disarm` does not check `/proc/PID/cmdline` (not available on macOS, run dirs are timestamped and the pid file is removed on every normal path); the home static arm stays an unrun recipe until the user runs it on hardware.

## 2026-12-11 · FEAT-010 (P4 review v1 fixes) · Auto

Done: laglens arm daemon now runs scenario seconds + 30 (`testbed.sh arm MODE DIR SECS`); `collect` copies this run's `decisions.jsonl` slice and fails the run if the daemon stopped early. `tick` events carry cpu, wans, queues, classes; replay and analysis read `tick` and `rate`/`params.kbit` (real-log tests added). Runner refuses an existing run folder; home static arm prints the CAKE recipe; SIM runs need `bitrate_mbps` and a budget abort prints a stop-the-load instruction. Server: JSON Content-Type + Origin checks, per-client rate limit, timeout. `vm_gate.txt` appended with commit; matrix moves failed cells aside; report flags unequal N and will not overwrite REPORT.md without `--force`; anonymiser scrubs host, home path, SIM name.
Justified: seed stays a manifest label only (nothing is random). LAN HTTP stays plain (documented). Nothing ran on Linux.

## 2026-12-11 · 06-experiments/FEAT-009 (R4.7 gaps) · Auto
Done: LabExecutor now runs `tv_dash` (per-TV iperf3 -R chunks, ports 5211+, writes `tv_goodput.json`), `game_udp` (ping 60 pps, 100 B, writes `game_rtt.txt`) and inject `bulk_upload` (HOME_UPLOADER, added to `scenarios/F.json` at t=43 s). `move_bulk_wan2` stays unsupported (S5 marked `star`). WIFI_STATION is not injectable in netns.
Not done: nothing ran on Linux; the user must run S3 and F in the VM.

## 2026-12-11 · 06-experiments/3-6 (waves B, C) · Auto
Done: `scenarios/{S1,S1v6,S2,S3,S4,S5,F}.json`; `lab/run_matrix.sh` (order scenario > run k > arm, `--dry-run`, `--ipv6` runs S1v6 via `LL_SRV=fd00:3::2`, existing run folders never overwritten, failures in `matrix_failures.txt`, skipped arms in `skipped.txt`); `lab/demo.sh` (new `results/demo_<time>/`, dashboard is a replay of the laglens run); `analysis/{summarize_matrix,make_charts,anonymise}.py`; `deploy/vm_gate.sh` writes `vm_gate.txt` via `GATE_OUT` or arg 1.
Gaps: LabExecutor cannot run S3 (`tv_dash`, `game_udp`) or S5 (`move_bulk_wan2`), and F only injects LINE_DOWN and ISP_PATH (no HOME_UPLOADER, WIFI). Those cells fail with a clear error until an executor change. REPORT locator and S2 numbers assume 20 ms probe spacing and align decisions to the run clock via the daemon start event (approximate). Nothing here ran on Linux.
How to run: `./lab/run_matrix.sh --dry-run`; real: `sudo ./lab/run_matrix.sh --scenarios S1,S2,S3,F --arms none,static,laglens --runs 5`, then `python3 analysis/summarize_matrix.py results/<date>`.

## 2026-12-11 · 05-ui-api/1-5 · Auto
Done: `laglens/ui/{server,replay}.py`, `index.html`, `style.css`, `app.js` (no CDN; CSP `default-src 'self'`, so no inline styles). Token: `token=None` makes the server generate it (`dashboard.token`, 0600, in the log's directory, path printed once); `LAGLENS_TOKEN` is an explicit override passed by `__main__`; an empty token on a non-loopback bind raises. `main` no longer refuses a LAN host without the env var (the server generates the token); test_daemon updated.
Differences: `action_id` in the boost reply is null unless the daemon shows it within 2 s (the daemon assigns ids); 429 for the rate limit, 421 for a Host mismatch, 403 for POSTs in replay. `State` gained `pending`.
How to run: `python -m laglens --replay fixtures/sample_decisions.jsonl [--port 8080 --seconds N]`; tests `tests/test_ui_*.py`. Not checked in a browser (none here): open the dashboard once to eyeball the layout.

## 2026-12-11 · 06-experiments wave A (tasks 1, 2, 7, 8, 10) · Auto
Done: `scenarios/runner.py` (one runner, `LabExecutor`/`HomeExecutor`, timed injects with ground truth in `events.jsonl`, manifest, REAL HOME refused without `vm_gate.txt` PASS), `scenarios/data_budget.py` (per SIM, 1600 MB stop incl. planned run, `data_usage.csv`, wired into the home runner), `testbed.sh` extras (`arm`, `CLIENTS=1`, `ISP2=1`, autorate), `clients/` role scripts + ESP32 sketch. Schema: `scenarios/README.md`.
Not done / unverified: testbed extras, `.ps1` scripts, sketch and the Lab/Home executors have not run on Linux or hardware (06/9 smoke is manual). autorate needs `CAKE_AUTORATE_DIR` + `CAKE_AUTORATE_CONFIG` (D6). isp2 has no NAT/policy routing yet (S5 scenario's job). vm_gate.sh does not yet write `vm_gate.txt`.
How to run: `sudo python3 -m scenarios.runner scenarios/S1.json --env lab --arm none --run 1` (needs S1.json from task 3).
Next: task 3 (scenario JSONs), then 4 and 5, then 6 (FEAT-006).

## 2026-12-11 · p3-close-p4-build/FEAT-002 (P3 review fixes) · Auto
Done: `stop` and `tick` (every 10 loops) events; `guard_skipped` event; estimator frozen during a pending RATE_CUT; expired actions leave the verifier; one `nft -f` per loop for marks; `testbed.sh run laglens` writes `daemon.log` and `decisions.jsonl` into the run dir; one level-int mapping (config).
Not done (manual VM): review #1 (fault-injected smoke showing verdict/action/verify on a kernel) and #2 (static-CAKE arm in the same session); also check that re-adding an existing nft element refreshes its 60 s timeout (unverified).
Notes: `--seconds`/`--once` exits do not call safe mode, run `--reset` after manual runs (docs/02 5.13). Token: daemon passes `token=None` meaning "server generates" (spec 05 task 1); `LAGLENS_TOKEN` is an accepted override.

## 2026-12-11 · 07-ml/1,2,4(code) · Auto
Done: `ml/generators/*.sh` (5 classes, `fixed|random` port arg), `ml/record_flows.py` (uses `features()`, columns match docs/02 s8, tested), `ml/train_classifier.py` (session split, LightGBM, abstain threshold) and `ml/evaluate.py` (rules vs ML report). Tests in `tests/test_ml_*.py`.
Not done: 07/3 recording is manual in the VM (>= 6 sessions per class, half of voice/game on random ports). The LightGBM end-to-end test skips on the Mac (numpy/lightgbm/sklearn absent), so train/evaluate with LightGBM is unrun; no `results/ml/report.md` exists (none from synthetic data).
How to run: `sudo ip netns exec ll-rtr python3 -m ml.record_flows --config configs/lab.json --label voice --session voice-01 --minutes 3` with `ml/generators/voice.sh 180 random` in parallel; then `python3 -m ml.train_classifier` and `python3 -m ml.evaluate`.
Next: user records in the VM (pip install lightgbm scikit-learn numpy), then train + evaluate produce the real report.

## 2026-12-11 · P3 VM ownership verification · Auto
Done: user verified in the UTM VM on commit ab694c7: ownership fix cab55f2 works, the results dir and `summary.json` are owned by `ubuntu` and readable without sudo, testbed shut down cleanly.
Latest S1 smoke (EMULATED netns, **SMOKE ONLY, NOT A RESULT**): idle p95 11.2 ms (500 samples); load p50 10.1, p95 10.4, p99 14.4 ms (1401 samples); jitter 0.56 ms; download goodput 93.2 Mbps.
Limits: smoke cannot separate the daemon from static CAKE. The 20 s daemon run had only start+enforce setup events (no verdict/action/verify), so it proves install/reset safety, not the act loop on a kernel.
Not done: spec 04 task 8 (`deploy/vm_gate.sh` G1-G7 on the PC VM with a real client) is DEFERRED to P5 as mandatory hardware, left unticked.
Next: P3 software is done (tag `p3-software-done` comes later); continue P4.

## 2026-12-11 · 04-act-safety/9 · Auto
Done: S1 quick smoke in the UTM Ubuntu VM on 47cf330 (`sudo OUT=results ./lab/testbed.sh run none` and `run laglens`, DOWN=100mbit UP=20mbit, IDLE_S=10, LOAD_S=30, label "EMULATED (netns)", 1 run each). Both produced `summary.json` (dirs `results/20261211-064700-none`, `results/20261211-064746-laglens`, in the VM, not committed). **SMOKE ONLY, NOT A RESULT** (N=1, no repeats, no CI).
| | none | laglens |
|---|---|---|
| idle p50/p95/p99 (ms) | 12.3 / 12.3 / 12.3 (500 samples) | 12.2 / 12.2 / 12.3 (500) |
| load p50/p95/p99 (ms) | 430.0 / 506.8 / 510.0 (1165) | 10.1 / 11.6 / 15.2 (1400) |
| jitter under load (ms) | 98.04 | 1.1 |
| download goodput (Mbps) | 95.5 | 93.1 |
| latency increase p95 (ms) | 494.5 | -0.6 |
Limit: this smoke cannot separate the daemon's own contribution (marks, rate control) from static CAKE. `run laglens` has the daemon install CAKE itself, and there is no static-CAKE arm in the same run; only `run cake` vs `run laglens` over repeats could show that.
Side issue fixed: `sudo ./lab/testbed.sh run` left `results/<run>/` root-owned, so a non-root `cat` got Permission denied. `testbed.sh` now chowns the run dir (and `OUT` if it created it) to `$SUDO_USER` after summarising.
Next: task 8 on the PC's VM (needs a real client; defer decision is Uma's).

## 2026-12-11 · 04-act-safety/6 · Auto
Done: Linux VM smoke PASSED (UTM Ubuntu, commit 3a6bf6a). `nft -c -f` accepted primary and fallback rulesets; daemon ran 20 s in ll-rtr with no error events (start level ADDON, caps all true, enforce setup ctinfo=true); `inet laglens` had the sets and chains mark_fwd, mark_pre; `--reset` left no trace (tc, nft, ip rule diff clean). First attempt failed on the chain name `fwd` (nft keyword), fixed in 3a6bf6a.
Observed, matches docs/02 5.13: a `--seconds N` exit (or `--once`) just ends the loop, with no `safe_mode` event and rules left installed until `--reset`; safe_mode is only for SIGINT/SIGTERM or 3 errors in 30 s (daemon.py `run`). Use `--reset-on-exit` or run `--reset` after timed runs. Behavior unchanged.
Also: `lab/testbed.sh up` failed without iperf3; it now checks ip, tc, nft, conntrack, jq, iperf3 and prints the apt command. Added `run laglens` mode (daemon in ll-rtr, reset afterwards) for task 9.
Next: task 8 on the PC's VM (needs a real client); task 9 in the UTM VM.

## 2026-12-11 · 04-act-safety/5 · Auto
Done: `laglens/daemon.py` (`run(cfg, collector, shell, seconds, loops, log, intents, state)`, states INIT-PROBE-SETUP-RUN-SAFE-EXIT; undoes `policy.expire()` and rolled-back actions, feeds `policy.record_result`; 3 errors in 30 s, SIGINT, SIGTERM -> `safe_mode` event; DIAGNOSE skips setup, rate control and marks) and `laglens/__main__.py` (`--config --dry-run --level NAME --no-dashboard --once --seconds --safe-mode --reset --reset-on-exit`). Non-loopback `dashboard.host` without env `LAGLENS_TOKEN` exits 2. The verify event carries the Lag Report text.
Dashboard: `ui.server.serve(state, log, intents, host, port, token)` is called in a thread if present (spec 05); intents are dicts `{kind: boost|cancel|correct, ...}` on the queue.
Results: tests/test_daemon.py; scripts/test.sh 176 pass, 5 skip. `--dry-run --once` on configs/lab.json runs on macOS (level DIAGNOSE there). Not run on Linux.

## 2026-12-11 · 04-act-safety/7 · Auto
Done: `deploy/pc_gateway_setup.sh [up|down]` (LAN IP, forwarding, NAT in own `ip laglens_nat`, dnsmasq, dashboard port dropped off the LAN iface in own `inet laglens_ui`), `deploy/reset.sh [--all]` (removes `inet laglens`, fwmark rule/table 200, per-WAN cake+ingress+IFB, airtime weights; reads ifaces from config via jq or `WANS`), hardened `deploy/laglens.service` (docs/09 5), `deploy/vm_gate.sh` (G1-G7 PASS/FAIL, nonzero on fail).
Not run on Linux: user runs them in the VM. G5 needs a client traceroute first; G6 needs a client iperf3 during the 20 s window.
Results: bash -n and shellcheck clean (info only); tests/test_deploy.py; scripts/test.sh green.

## 2026-12-11 · 04-act-safety/3 · Auto
Done: `laglens/act/policy.py` `Policy(cfg, caps, clock=time.monotonic)`: `intervene(verdict, sample, rates)` (rates `{(wan,dir): kbit}`) returns 0 or 1 Action per verdict per table in docs/02 5.11 (RATE_CUT x0.85 floored at min_frac, PATH picks top bulk host, AIRTIME/PATH FULL only, DIAGNOSE none); `marks(sample)`, `boost(ip, minutes)` (raises PolicyError over limits), `cancel(id)`, `expire(now)` returns actions for the caller to undo, `record_result(VerifyResult)` frees the WAN and drives the 60 s back-off after 3 rollbacks in 5 min.
Not done: daemon must call enforcer.apply/undo and verifier.start for returned actions.
Results: tests/test_policy.py 20 tests; scripts/test.sh green (160, 5 skip).

## 2026-12-11 · 04-act-safety/2 · Auto
Done: `laglens/act/enforcer.py` `Enforcer(cfg, shell, log, caps=None)`: setup (CAKE per WAN, ctinfo ingress with retry without DSCP restore, nft script via temp file, fallback rules + PATH off on rejection, PATH setup with 2 WANs), set_rate (bounded by min_frac floor and line), mark_flows (v4+v6, 60 s), apply/undo for all 6 kinds (fills `action.undo["cmds"]`), failed apply runs undo then re-raises, safe_mode, reset (builders only). Params contract is in the module docstring for policy.
Results: tests/test_enforcer.py 24 tests (dry-run, FailShell for failures); scripts/test.sh green. Not run on Linux (task 6 manual).

## 2026-12-11 · 04-act-safety/1 · Auto
Done: `laglens/act/probe.py` `probe(cfg, shell) -> Capabilities` (modinfo sch_cake/ifb/act_ctinfo, nft/conntrack --version, `iw phy` local or via ssh for AIRTIME_FAIRNESS/AQL). FULL = cake+nft+wifi iface+airtime, PARTIAL = no airtime, ADDON = no wifi iface, else DIAGNOSE. `level_override` (int 0..3 = FULL..DIAGNOSE, or level name) wins and is noted in caps.notes.
Results: tests/test_probe.py 8 tests; scripts/test.sh green.

## 2026-12-11 · 04-act-safety/4 · Auto
Done: `laglens/act/verify.py` (`Verifier.start/tick/pending`): keep if after <= before*(1-improve_frac) or <= ok_ms, else rollback; bulk guard (median bulk kbps of cls=bulk flows < bulk_guard_frac*before, skipped for BOOST); no samples at deadline extends once, then rollback. `tick(sample, metric_fn, bulk_fn=bulk_kbps)`, metric_fn(sample)->ms or None; `start(..., now=None)` defaults to action.created_ts.
Results: tests/test_verify.py 9 tests; scripts/test.sh green.

## 2026-12-11 · P2 review fixes · Auto
Done: `min_frac` 0.2 -> 0.1 in configs/lab.json, home_pc.json, config and estimator defaults, docs/02 example (0.2 floored a 100 Mbps line above the 18 Mbps R2.5 target). Classifier keeps corrections on an empty flow list. Ping and device probe failures now log throttled error events. Collector pool sized to 2x job count. Wi-Fi airtime deltas tracked every locate() call (first sight counts 0). Added tests (real-config floor, below-base flat trace, empty-read corrections, ping error).
Not fixed: conntrack '' vs real failure (Shell.read cannot tell them apart; corrections now survive anyway). Locator 300 s baseline absorbing long congestion: needs real traces, tracked in the P4 exit checklist (phases/P4_ui_experiments_ml.md).
Results: scripts/test.sh 99 pass, 5 skip.

---

## Fri 11 Dec 2026 · P2 wrap-up (specs 02 + 03) · Auto
- **Done:** all 13 tasks of specs 02 and 03; 95 tests pass, 5 skipped (4 `real_*` fixture tests, 1 Linux-only collector smoke test). Local tag `p2-done`, not pushed.
- **Note:** `fixtures/real_*` are absent, so R2.1 is verified on synthetic fixtures only. The estimator test uses `min_frac=0.1` because lab `min_frac` 0.2 on a 100 Mbps line floors at 20 Mbps, so 18 Mbps is unreachable.
- **Next:** P3 (spec 04 Act and safety). Push `main` and tags from a networked shell.

---

## Fri 11 Dec 2026 · P0/P1 wrap-up · Auto
- **Done:** `.venv` created (Python 3.15.2), 45 tests green; `docs/08` §1 lists the extra optional args of `net/commands.py`; secrets scan clean (only token-handling hits, placeholder MACs/IPs); local commit `61d6487` and tag `p1-done`.
- **Blocked:** `git push` failed (`Could not resolve host: github.com`); retry from a networked shell, then `git push --tags`. Brew install of python@3.12 failed (no write permission on /opt/homebrew).
- **Open (user):** UTM VM + checks, PC VM gate G1-G7, lab baseline, `fixtures/real_*`, ask lender for the Wi-Fi device (D3). P2 not started.

---

## Fri 11 Dec 2026 00:40 IST · 01-foundation/8 · strongest model ([hard], D15)
- **Done:** `laglens/net/commands.py` (pure builders returning `(cmds, undo)`: `cake_setup`, `cake_rate`, `nft_table` (+ `fallback=True`), `nft_add/nft_del`, `path_setup`, `airtime`, `safe_mode`, `reset`; constants `NFT_APPLY`, `NFT_DELETE_TABLE`) and `tests/test_commands.py` (13 golden tests vs `docs/02` §6). Suite 45 tests green: **P1 exit check holds**.
- **Note:** `wan` args are config `Wan` objects (IFB defaults to `ifb-<iface>`); the CAKE rate is `int(line x shape_frac)`. Elements and set names are validated. Only the generated recipe strings are tested; real syntax is checked in spec 04 task 6 on Linux.
- **Still open (user's work, PC side):** lab baseline (`results/lab-baseline/`) and real fixtures (`fixtures/real_*`).

---

## Thu 10 Dec 2026 23:52 IST · 01-foundation/6 · Auto
- **Done:** `laglens/core/config.py` (`load(path)`, `from_dict(d)`, `Config` + nested dataclasses, `ConfigError`) and `tests/test_config.py` (6 tests: lab and home load, missing key names `wans[0].iface`, wrong type, defaults, `_` keys ignored and unknown keys warn via logger `laglens.config`, broken file). Suite passes.
- **Note:** required keys: `lan_iface`, `wans` (name, iface, down_kbit, up_kbit, probe_target), `devices[].name/ip`; the rest default. No token field (D13): the daemon must refuse a non-loopback `dashboard.host` without a token (not checked here).

## Thu 10 Dec 2026 23:51 IST · 01-foundation/7 · Auto
- **Done:** `laglens/core/decisionlog.py` (`DecisionLog(path, max_bytes=50MB, memory=500)`, `.write(type, **fields)`, `.tail(n)`, `.since(ts)`) and `tests/test_decisionlog.py` (4 tests: fixture round-trip, memory cap/since, rotation, disk error). Suite passes via `scripts/test.sh`.
- **Note:** `write` accepts an optional `ts=` field (else `time.time()`). Rotation renames the file to `<path>.1` (one backup, overwritten). A disk error keeps the event in memory and emits one `RuntimeWarning` per failure streak. `.tail`/`.since` read memory only.
- **Next:** tasks 5 and 6 (other agents), then 8.

---

## Thu 10 Dec 2026 ~23:51 IST · 01-foundation/5 · Auto
- **Done:** `laglens/core/shell.py` (`Shell(dry_run, netns="", ssh="")`, `run/read/ok/history`, `ShellError`) and `tests/test_shell.py` (7 tests, pass via `scripts/test.sh`).
- **Note:** dry-run `run()` records and returns `""`; `read()`/`ok()` always execute and are not recorded. Prefixes: netns `ip netns exec <ns> ...`, then ssh `ssh -o BatchMode=yes -- <target> '<quoted cmd>'` (outermost). Netns name checked with `validate.iface`; ssh target must not start with `-`. `check=False` swallows timeout/exec errors (returns `""`); `check=True` raises `ShellError`. No `error` event logged yet (DecisionLog is task 7).
- **Next:** tasks 6, 7, then 8.

---

## Fri 11 Dec 2026 IST · 01-foundation/3 · Auto
- **Done:** `laglens/core/validate.py` (`ip`, `mac`, `iface`, `cls`, `minutes`, `flow_key`, all raise `ValueError`, return normalised value) and `tests/test_validate.py` (7 tests, injection strings rejected). Passes with `python3 -m unittest tests.test_validate`.
- **Note:** class names are hard-coded (voice, game, video, bulk, best_effort) to avoid depending on `contracts.py`. `flow_key` format is `proto|lan_ip|lan_port|remote_ip|remote_port`; proto must be tcp/udp/icmp/icmpv6.
- **Next:** remaining Wave A tasks, then Wave B (5, 6, 7). Not a git repo, nothing committed.

---


## Fri 11 Dec 2026 ~00:10 IST · 01-foundation/4 · Auto
- **Done:** `laglens/metrics/stats.py` (pct, added_latency, jitter, loss_pct, jain, settle_time, rpm, mape; pure stdlib) and `tests/test_stats.py` (6 hand-computed tests, pass).
- **Note:** `settle_time(series, t_step, limit_ms, hold_s)` takes `(t, rtt_ms)` samples and an absolute limit (caller passes idle median + 30). Rolling 1 s p95 per `docs/04`; returns None if never settled or the series ends before `hold_s`.
- **Next:** Wave B (tasks 5, 6, 7) after 2 and 3 finish.


## Fri 11 Dec 2026 IST · 01-foundation/2 · Auto
- **Done:** `laglens/core/contracts.py` copied verbatim from `docs/02` §2; `tests/test_contracts.py` (2 tests: one of each dataclass, constants) passes with `python3 -m unittest`.
- **Next:** rest of Wave A (3, 4), then Wave B.

## Thu 10 Dec 2026 ~23:59 IST · 01-foundation/1 · Auto
- **Done:** package layout (`laglens/` + `core parsers metrics net sense brain act ui`, empty `__init__.py`), empty dirs `scenarios deploy clients ml analysis tests results scripts`, `scripts/test.sh`, `requirements-ml.txt` (lightgbm, scikit-learn, numpy, pandas, matplotlib).
- **Note:** `test.sh` uses pytest if installed, else `unittest discover` (the spec's command); pytest is not installed on this Mac (Python 3.15.2). With no tests yet it exits 5 ("NO TESTS RAN"), which is expected until tasks 2-4 add tests. Not a git repo, so nothing committed.
- **Next:** tasks 2, 3, 4 in parallel (Wave A).

---
## Thu 10 Dec 2026 ~23:00 IST · docs/apply-final-decisions · Auto
- **Done:** D1–D17 written into `DECISIONS.md` (Decision column authoritative; weekdays fixed to Dec 2026) and propagated to docs, steering, specs, configs. Key changes: PC = Ubuntu **VM** on Windows with gate G1–G7 (D14); 2 GB per SIM per day (D17); deck = content + charts only, Uma designs (D9); LAN dashboard with token (D13); CapCut, both narrate (D10, D11); test day Sat 12 Dec 10:00–15:00 tentative, code freeze moved to Sat 12 Dec 18:00.
- **Pending checkpoints (nothing verified yet):** D14 VM gate (tonight/P0), D2 Fri 12:00, D3 Fri 18:00, D5 Fri 22:00, D6 30-min cap, D17 usage log on test day, D12 Sun 12:00. No hardware checked, no experiments skipped yet.
- **Open items:** official submission deadline UNVERIFIED (23:59 IST is only a recorded note; confirm on the portal); hackathon rules on public repos; hypervisor choice and USB/NIC passthrough on the PC.
- **Impact report:** `.agents/tasks/task-apply-final-decisions/impact-report.md`. No code written, no install done.

## 10 Dec 2026 · planning · (prepared in Claude Code)
- **Done:**
  - plan, steering, 8 specs, HLD/LLD, security, UI style, Kiro workflow, test plan, test-device kit, risks, decisions;
  - fixtures and configs;
  - existing `lab/testbed.sh` (its CAKE arm has **never run on a real kernel**) and `tools/split_rtt.py`.
- **Not done:** no code, no measured numbers, Wi-Fi device not borrowed yet.
- **Next:** Phase 0 in `docs/03_BUILD_PLAN.md`. Answer `DECISIONS.md` D1, D14, D15, D16 first.
