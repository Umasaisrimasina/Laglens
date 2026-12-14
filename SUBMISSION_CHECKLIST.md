# SUBMISSION CHECKLIST (Round 2)

Checked on 12 Dec 2026 and updated 13 Dec 2026 after independent final verification of the corrected REAL HOME rerun. EMULATED lab results remain unchanged and separately labelled. The rebuilt PPTX is current; the PDF remains a stale manual export.

REAL HOME result label: **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).** Canonical supplied values are in `FINAL_RESULTS_PLACEHOLDERS.md`.

Sources: S1 = `results_n3/20261212/REPORT.md`. S2 = `results_s2ts/20261212/REPORT.md` (the S2 section of `results_n3` is superseded and not used). S3 = `results_s3/20261212/REPORT.md`. F = `results_f/20261212/REPORT.md`. S1v6 = `results_s1v6/20261212/REPORT.md`. S2 goodput = `results_s2ts/20261212/emulated/S2/<arm>/run{1,2,3}/summary.json` (`download_goodput_mbps`, the REPORT has no goodput column). Classifier = `results/ml/report.md`.

## 1. Slide -> number -> file -> label -> N

| Slide | Number on slide | Source file | Label | N | Match |
|---|---|---|---|---|---|
| 2 | 41 of 47 homes with a Wi-Fi bottleneck | arXiv:2311.05499 (cited on slide) | Published study, not ours | n/a | yes (external) |
| 5 | CPU S1 0.25 % | results_n3 REPORT, CPU table, S1 mean | EMULATED | 3 | yes |
| 5 | CPU S2 0.17 % | results_s2ts REPORT, CPU table, S2 mean | EMULATED | 3 | yes |
| 6 | Rules macro-F1 0.458, abstain 0.951 | results/ml/report.md, LOSO table | EMULATED, generator traffic | 6 folds, 30 sessions | yes |
| 6 | LightGBM all features 0.871, abstain 0.056 | results/ml/report.md | EMULATED, generator traffic | 6 folds | yes |
| 6 | LightGBM without remote_port 0.595, abstain 0.928 (92.8 %) | results/ml/report.md, ablation table | EMULATED, generator traffic | 6 folds | yes |
| 6 | S2 settle: none never (3 of 3), static never (3 of 3), LagLens 2.0 s (2.0 to 2.0) | results_s2ts REPORT, S2 table | EMULATED | 3 | yes |
| 6 | Estimator error 2.0 % (1.9 to 2.0) | results_s2ts REPORT | EMULATED | 3 | yes |
| 6 | Added p95 after drop: LagLens 0.1, none 498.9, static 499.8 ms | results_s2ts REPORT | EMULATED | 3 | yes |
| 7 | 100/20 Mbps, base RTT 10 ms, ping every 20 ms, N=3 per arm | results_n3 and results_s2ts REPORT headers, `matrix_manifest.txt` | EMULATED | 3 | yes (ping spacing is the design value; ping's real spacing is about 22 ms per the s2ts REPORT) |
| 7 | REAL HOME idle 20.8/20.8 ms; load p50 100-250/21-27 ms; p95 220/27 ms; p99 300/35 ms; added p95 199/6 ms; loss 0.0-0.5%/0.0-0.2%; goodput 38.2/34.3 Mbps | supplied corrected rerun values in `FINAL_RESULTS_PLACEHOLDERS.md` | REAL HOME | 2 per arm | yes; approximate runs are in slide 7 notes |
| 8 | S1 added p95: none 493.0, static and LagLens "about 0" | results_n3 REPORT S1 table (-1.0, -1.0) | EMULATED | 3 | yes, bars rounded and raw -1.0 ms stated in the footnote |
| 8 | S1 goodput 95.5 / 85.8 / 85.8 Mbps | results_n3 REPORT S1 table | EMULATED | 3 | yes |
| 8 | S2 goodput after drop 49.6 / 45.8 / 30.7 Mbps | results_s2ts `summary.json` per run (none 49.6/49.7/49.4, median 49.6; static 45.8 x3; laglens 30.7 x3) | EMULATED | 3 | yes |
| 8 | S2 settle and added p95 (repeat of slide 6 values) | results_s2ts REPORT | EMULATED | 3 | yes |
| 8 | S3 game added p95: none 11.7, static 1.0, LagLens 0.6 ms | results_s3 REPORT, S3 table | EMULATED | 3 | yes |
| 8 | S3 each TV 33.5 Mbps, Jain 1.000, no starvation | results_s3 REPORT | EMULATED | 3 | yes |
| 8 | S3 laglens 0.5 to 1.6 vs static 0.9 to 1.8 ms (overlap) | results_s3 REPORT, "do not favour us" | EMULATED | 3 | yes |
| 8 | F: LINE_DOWN P/R/F1 1.00, 0.1 s; ISP_PATH 1.00, 0.2 s; HOME_UPLOADER recall 0.00 | results_f REPORT, fault bench table | EMULATED, laglens arm | 1 | yes (miss added to "do not favour us"; the report says none found) |
| 8 | S1v6 added p95 none 493.5, static and LagLens about 0 (-1.9, -1.0) ms | results_s1v6 REPORT | EMULATED | 1 per arm | yes |
| 8 | S1v6 goodput 94.2 / 84.6 / 84.7 Mbps; 89.9% of none | results_s1v6 REPORT; 84.7 / 94.2 = 0.8992 derived | EMULATED | 1 per arm | yes (derived) |
| 8 | CPU S1 0.25 % (results_n3), S2 0.17 % (results_s2ts) | see slide 5; footnote names both folders | EMULATED | 3 | yes |
| 8 | "89.8% of none (85.8 / 95.5) against the 90% target" | derived: 85.8 / 95.5 = 0.8984. The REPORT prints "90%" (rounded) | EMULATED | 3 | yes (derived, consistent with STATUS.md 89.8 to 89.9 %) |
| 9 | "about 180 ms" and "about 22 ms" in the Lag Report sentence | none; example wording | labelled "not a measurement" on the slide | n/a | yes (labelled) |
| 5, 10 | 3 rollbacks, 3 errors in 30 s, max 2 boosts | `docs/02`, code defaults | design settings, not results | n/a | yes (configuration, not measured) |

Mismatches found: none. Numbers that do not appear on slides but exist in the sources are not listed.

## 1b. EMULATED re-check 13 Dec 2026 (before corrected REAL HOME results)

This section records the earlier EMULATED consistency check. Those values remain unchanged. Current REAL HOME video and README values are checked separately in section 1c. Source values re-read from the files: S1 (results_n3) 493.0 / -1.0 / -1.0 ms, goodput 95.5 / 85.8 / 85.8 Mbps, N=3. S2 (results_s2ts) settle never / never / 2.0 s, p95 after drop 498.9 / 499.8 / 0.1 ms, estimator error 2.0 %, goodput 49.6 / 45.8 / 30.7 Mbps (summary.json), N=3. Classifier (results/ml/report.md) 0.458 / 0.871 / 0.595, 6 folds, 30 sessions. S3 (results_s3) 11.7 / 1.0 / 0.6 ms, 33.5 Mbps per TV, Jain 1.000, N=3. F (results_f) LINE_DOWN 0.1 s, ISP_PATH 0.2 s, HOME_UPLOADER recall 0.00, N=1. S1v6 (results_s1v6) 493.5 / -1.9 / -1.0 ms, 94.2 / 84.6 / 84.7 Mbps, N=1. CPU S1 0.25 %, S2 0.17 % (results_s2ts, not the superseded 0.33 in results_n3).

| Where | Number | Source | Label | N | Match |
|---|---|---|---|---|---|
| NARRATION, TELEPROMPTER, captions, slide 8 notes (S1 voice) | 493 ms, near zero, 85.8 against 95.5 megabits | results_n3 REPORT S1 | EMULATED, spoken "Emulated lab, three runs" | 3 | yes |
| same (S2 voice) | 100 to 20 megabits, 2.0 seconds, 30.7 against 45.8 | results_s2ts REPORT and summary.json | EMULATED, spoken "Emulated, three runs" | 3 | yes |
| same (results voice) | 0.871, 0.458, 0.595, six folds | results/ml/report.md | EMULATED generator traffic | 6 folds | yes |
| same (results voice) | 89.8 percent, 90 percent target | derived 85.8 / 95.5 = 0.8984, spoken as "under our target" | EMULATED | 3 | yes |
| same (problem voice) | 41 of 47 homes | arXiv:2311.05499 | published study, "in one study" | n/a | yes |
| NARRATION, TELEPROMPTER, captions, README | REAL HOME added p95 199 / 6 ms and goodput 38.2 / 34.3 Mbps | supplied corrected rerun values in `FINAL_RESULTS_PLACEHOLDERS.md` | REAL HOME | 2 per arm | yes |
| README results table | S1, S2, S3, F, S1v6, classifier rows | the files in the Source column | EMULATED (heading) | 3, 3, 3, 1, 1, 6 folds | yes |
| README | S1v6 laglens 89.9 % of none | derived 84.7 / 94.2 = 0.8992 | EMULATED | 1 | yes (derived) |
| Slides 1 to 10 (pptx) | all numbers in the table of section 1 | as above | as above | as above | yes, no change since section 1 |

Findings:
- The EMULATED values in sections 1 and 1b remain unchanged.
- Current REAL HOME values are supplied separately: idle median 20.8/20.8 ms; load p50 100-250/21-27 ms; load p95 220/27 ms; load p99 300/35 ms; added p95 199/6 ms; loss 0.0-0.5%/0.0-0.2%; goodput 38.2/34.3 Mbps, none/LagLens.
- Approximate per-run added p95 and goodput: none run 1 about 180 ms and 38.0 Mbps, none run 2 about 220 ms and 38.4 Mbps, LagLens run 1 about 5 ms and 34.1 Mbps, LagLens run 2 about 7 ms and 34.5 Mbps.
- The earlier quick attempt's 0.0 Mbps load capture is a superseded failure, not the status of the corrected rerun.
- Slide 7 and the generated PPTX contain the corrected REAL HOME result and passed the FEAT-004 independent rebuild and structural check.
- No target is shown as a result. The EMULATED 89.8% and 89.9% values remain stated as below the 90% target.
- Slide 1 intentionally omits student roll numbers from presentation outputs. Team names, roles, degree details and institution remain present.
- Slide 10 link: `github.com/Umasaisrimasina/Laglens` under "Code, setup and results". Present as an external hyperlink targeting `https://github.com/Umasaisrimasina/Laglens`; judges must be able to open the repo (D12).
- Fixed: `video/EDIT_GUIDE.md` and `video/NARRATION.md` used old clip and asset names (C5, C6, C1_hook_freeze, caption_card_Mx, label_real_call). They now use the names in `RECORDING_CHECKLIST.md` and `video/assets/`.
- Slide 9 says "the clips for it are planned, not recorded". Edit that line in `deck/tools/build_deck.py` and rebuild the deck before the final PDF export if the clips exist by then; otherwise the sentence stays true.
- The PDF on disk (1,665,221 bytes) is stale: it predates the final deck rebuild (`LagLens_Round2.pptx`, 1,011,341 bytes). Re-export before upload. Slides 5, 7, 8 and 10 must be checked for text overflow in the exported PDF.
- Video length: `NARRATION.md` totals 160 s (2:40). The portal limit is 3:00; the target is 2:55 at most.

## 1c. Corrected REAL HOME rerun

**REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).**

| Metric | none | LagLens |
|---|---:|---:|
| Idle RTT median | 20.8 ms | 20.8 ms |
| Load RTT p50 | 100-250 ms | 21-27 ms |
| Load RTT p95 | 220 ms | 27 ms |
| Load RTT p99 | 300 ms | 35 ms |
| Added latency p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

Approximate per-run added p95 and goodput were none run 1 about 180 ms and 38.0 Mbps, none run 2 about 220 ms and 38.4 Mbps, LagLens run 1 about 5 ms and 34.1 Mbps, and LagLens run 2 about 7 ms and 34.5 Mbps.

The earlier quick attempt recorded 0.0 Mbps because its client load failed. It is superseded and is not a performance result. REAL HOME and EMULATED values must remain visibly separate. Slide 7 and the PPTX have been rebuilt and verified; manually re-export `deck/LagLens_Round2.pdf` from that PPTX.

## 2. Content checks

| Check | Result |
|---|---|
| Student roll numbers | Intentionally absent from slide 1 and presentation outputs; team names, roles, degree details and institution remain present |
| Limitations slide | Present (slide 10, "Production path, limitations, repository"; also a "do not favour us" box on slide 8) |
| Unlabelled numbers | None found: every result carries its REAL HOME or EMULATED label and N on the slide or its caption |
| "Target" shown as a result | None. The only "target" is the 90 % goodput target on slide 8, shown as a missed criterion under "Results that do not favour us" |
| Real-home numbers | Corrected rerun values are in section 1c and remain separate from the EMULATED slide table. The current PPTX shows the aggregate values on slide 7 and the approximate per-run values in slide 7 notes. |
| Slide 10 wording | Slide 10 says S4 and S5 are not measured. S3, F and S1v6 are measured EMULATED runs shown on slide 8. |
| Optional VM runs (S3, F, S1v6) | Done 12 Dec: result files committed (24bd1a7), numbers on slide 8 and in the table above (rows 8 S3, F, S1v6). Slide 10 now says S4, S5 not measured |

Final verification on 13 Dec 2026: `scripts/test.sh` passed 489 tests with 17 skipped. The final deck rebuild produced exactly 10 slides. `unzip -t` and all 102 XML parts passed; slide 7 contains the exact label and aggregate values, its notes contain all four approximate runs, and all 17 slide 7 shapes fit within the 12192000 by 6858000 EMU canvas. Scans found no unresolved REAL placeholder token, active stale no-result assertion, unsupported invented REAL HOME range, or prediction wording. `deck/LagLens_Round2.pdf` was not regenerated and remains stale.

## 3. Repo files
| File | State |
|---|---|
| `README.md` | exists |
| `SETUP.md` | created now (short; versions marked UNVERIFIED where not recorded) |
| `LICENSES.md` | created now (every licence UNVERIFIED offline; LagLens's own licence not chosen) |
| `FEATURES.md`, `deck/INVENTORY.md`, `video/NARRATION.md`, `deck/PDF_EXPORT.md` | exist |
| `docs/architecture.png` | does not exist (the architecture is drawn as shapes on slide 4) |

## 4. Anonymisation scan (D16)
Scanned tracked files under `results/`, `results_n3/`, `results_s2ts/`, `fixtures/`, `docs/`, `deck/` for MACs, public-looking IPv4, IPv6 non-ULA/non-link-local, and `enx`/`wlx` interface names. Result files were NOT rewritten.

| Class | Hits | Verdict |
|---|---|---|
| MAC addresses | Only `00:00:5e:00:53:01` and `:03` (RFC 7042 documentation MACs) in `fixtures/EXPECTED.md` and `fixtures/synthetic_iw_station_dump.txt` | fine, synthetic |
| Interface names embedding MACs (`enx...`, `wlx...`) | none | fine |
| Public IPv4 | `1.1.1.1` in `docs/01` and `docs/14` (public DNS resolver, probe target); `142.250.82.10` in `docs/02` (example) | not a home address; fine |
| Result files, IPv4 | Only 10.0.x.x lab addresses (e.g. `local_host 10.0.1.2`, `remote_host 10.0.3.2` in iperf3 JSON) | fine |
| IPv6 | Pattern hits in `results*/` are iperf3 timestamps, not addresses. No 2401: in results | fine |
| Airtel IPv6 prefix | `docs/14_REAL_HOME_TEST_PLAN.md:80` has `2401:4900:xxxx:xxxx::/64`: the host part is masked but the first two groups (ISP block) are shown, and the router model is named | REVIEW: Uma may mask it further to `2401:xxxx:...` before making the repo public. Reported, not changed |

## 5. Secrets scan (docs/09 section 7)
Commands run:
```
git grep -nIE "(password|passwd|secret|token|BEGIN [A-Z ]*PRIVATE KEY)" -- . ':!docs/*' ':!.kiro/*'
git ls-files | grep -E "\.local\.json$|\.pcap|\.pem$|\.key$"   -> ok (no tracked match)
```
129 hit lines in 40 files. Classification:

| Files | Nature | Verdict |
|---|---|---|
| `laglens/ui/server.py` (30), `laglens/ui/app.js`, `laglens/ui/index.html`, `laglens/__main__.py`, `lab/mark_check.sh`, `tests/test_ui_server.py` (15), `tests/test_daemon.py`, `tests/test_p4_review.py`, `scenarios/runner.py`, `tests/test_parser_conntrack.py` | Dashboard token handling code, tests, and the word "token" in unrelated senses (a plain file/name token, a conntrack family token) | expected |
| `clients/esp32_slow_station/secrets.example.h` | Placeholder `"your-wifi-password"`; the real `secrets.h` is git-ignored (`.gitignore:19`) | expected, fake |
| `clients/esp32_slow_station/*` README and `.ino` | Instructions to keep `secrets.h` out of git | expected |
| `.gitignore`, `README.md`, `DECISIONS.md`, `FEATURES.md`, `HANDOFF.md`, `configs/home_pc.json` (comment), `phases/`, `video/*` | Prose about tokens and secrets | expected |
| `.agents/tasks/**` (planning files) | Prose about tokens in task descriptions | expected |

Real values found: none. A real token, key or Wi-Fi password was not seen in any hit line. Also note `docs/`, `.kiro/` are excluded by the documented command; `docs/` was covered by the anonymisation scan above.

## 6. Upload list (portal)

| # | File | Limit | Target | Current state |
|---|---|---|---|---|
| 1 | `deck/LagLens_Round2.pdf`, 10 slides | 10 MB maximum | 9.5 MB or less | Stale PDF on disk is 1,665,221 bytes. Re-export from Keynote; the new file should be about the same size. Check with `ls -l`. |
| 2 | Video, MP4 (`LagLens_demo.mp4`) | 50 MB maximum, 3:00 maximum | 45 MB or less, 2:55 or less | Not recorded or edited yet. Plan: 2:40, about 38 MB (`video/EDIT_GUIDE.md`). |
| - | Repo | The portal has no repo field | Link on slide 10 | `github.com/Umasaisrimasina/Laglens` on slide 10 under "Code, setup and results". |

The pptx (1,011,341 bytes) is not an upload item. Do not commit the video or clips.

## 7. Portal steps (Uma, by hand)

1. Open the portal and select the case study **Case Study 3_MCV_Adaptive QoS Engine for Mixed Home Broadband Traffic**.
2. Upload 1: `LagLens_Round2.pdf`. Check the size first: `ls -l deck/LagLens_Round2.pdf` must show at most 10,000,000 bytes (target 9.5 MB, 9,500,000 bytes).
3. Upload 2: the video. Check `ls -l` (at most 50 MB, target 45 MB) and `mdls -name kMDItemDurationSeconds` (at most 180 s, target 175 s or less).
4. Check that slide 10 shows the GitHub link and the repo is reachable by judges (D12).
5. Click Submit.
6. Take a screenshot of the confirmation page. Save it outside the repo, and note the time.

## 8. Uma must do by hand
- [ ] Re-export `LagLens_Round2.pdf` from `deck/LagLens_Round2.pptx` (`deck/PDF_EXPORT.md`), check slides 5, 7, 8 and 10 for overflow, check the size is at most 9.5 MB.
- [ ] Then re-render the slide PNGs: `swift deck/tools/render_slides.swift deck/LagLens_Round2.pdf video/assets 1,2,3,4,6,8,10 && swift deck/tools/render_cards.swift video/assets`.
- [ ] Record the clips (`video/RECORDING_CHECKLIST.md`): M4 (safe mode), M6 (ADDON), C_S2_drop, optional M5, C_S1_none/C_S1_laglens if not yet filmed; none confirmed recorded. M2 is the synthetic fixture replay or cut. Do not use `R_quick_take` as a result. The live dashboard through the SSH tunnel is UNVERIFIED; replay is the fallback. For M5, "NO_TRACE_OK" is not printed by the code; the proof is empty `tc` and `nft` output after `--reset`.
- [ ] Build the video in CapCut (`video/EDIT_GUIDE.md`), 2:40, at most 45 MB.
- [ ] Decide D12 (public or private repo) and choose a licence. The repo must be readable by the judges.
- [ ] Optional: mask `2401:4900` in `docs/14` line 80.
- [ ] Confirm the official deadline (UNVERIFIED; internal target Sun 13 Dec 18:00).
- [ ] Push (the agent does not push).
- [ ] Submit on the portal (section 7) and keep the confirmation screenshot.
