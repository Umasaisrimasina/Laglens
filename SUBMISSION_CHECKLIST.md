# SUBMISSION CHECKLIST (Round 2)

Checked on 12 Dec 2026 against `deck/LagLens_Round2.pptx` (10 slides). Slide text was extracted from the pptx XML (zipfile + `a:t` text) and compared with the source files by hand. All results are EMULATED (lab netns inside a VM, 100/20 Mbps, base RTT 10 ms). No real-home number is on any slide.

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

## 2. Content checks

| Check | Result |
|---|---|
| Roll numbers: Uma 2023000511, Chenna Kesav 2023000452 | Present exactly on slide 1 |
| Limitations slide | Present (slide 10, "Production path, limitations, repository"; also a "do not favour us" box on slide 8) |
| Unlabelled numbers | None found: every result carries EMULATED and N on the slide or its caption |
| "Target" shown as a result | None. The only "target" is the 90 % goodput target on slide 8, shown as a missed criterion under "Results that do not favour us" |
| Real-home numbers | None |
| Slide 10 wording (fixed 12 Dec) | Slide 10 now says "S3 to S5, F, S1v6 not measured", matching slide 7. S6 and S7 have no scenario file in `scenarios/`. Decks regenerated, 10 and 15 slides, zip and XML valid |
| Optional VM runs (S3, F, S1v6) | Done 12 Dec: result files committed (24bd1a7), numbers on slide 8 and in the table above (rows 8 S3, F, S1v6). Slide 10 now says S4, S5 not measured |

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

## 6. Upload list
1. `deck/LagLens_Round2.pptx` (10 slides).
2. `LagLens_Round2.pdf`: NOT PRODUCED. Keynote automation failed (error -13056) and LibreOffice is not installed. Uma must export by hand (`deck/PDF_EXPORT.md`).
3. Final video MP4, 3:00 or shorter. Portal size limit UNVERIFIED. Do not commit the video.
4. Repo link: https://github.com/Umasaisrimasina/Laglens. Public or private is decision D12 (Uma). Before making it public: re-run the scans above, check the hackathon rules allow a public repo, and add a `LICENSE` file for LagLens itself.

## 7. Uma must do by hand
- [ ] Export `LagLens_Round2.pdf` from `deck/LagLens_Round2.pptx` (Keynote or PowerPoint, follow `deck/PDF_EXPORT.md`) and check the layout.
- [ ] Record clips C1, C5, C6, M1 to M6 (`video/RECORDING_CHECKLIST.md`). No clips exist yet.
- [ ] Build the video in CapCut (`video/NARRATION.md`, `deck/LagLens_Video.pptx`), 3:00 or shorter, check the portal size limit.
- [x] Optional VM runs (S3, F, S1v6): results are on slide 8.
- [ ] Decide D12 (public or private) and choose a licence for the repo.
- [ ] Consider masking the `2401:4900` prefix in `docs/14`.
- [ ] Confirm the official deadline and the portal upload limits (both UNVERIFIED).
- [ ] Push (the agent does not push).
- [ ] Submit on the portal and keep the confirmation screenshot.
