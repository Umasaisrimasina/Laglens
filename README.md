# LagLens

Team Freaks · TELIPORT Season 4 · Case Study 3 (MCV) · Round 2 (deadline Sun 13 Dec 2026, 23:59 IST).

LagLens is a home-gateway daemon that finds out why a call or game lags and fixes it on the gateway. It watches flow counters, queue state and probe round-trip times. It never reads packet payloads. When delay under load rises, it names the likely cause (line down, a home device hogging the uplink, a Wi-Fi station, the ISP path). It then applies a bounded fix with Linux `tc` CAKE, checks that delay improved, and undoes the change if it did not.

The repository contains separate EMULATED lab results and REAL HOME results. The corrected successful rerun is **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).** The earlier quick attempt with 0.0 Mbps goodput was a failed load capture and is superseded.

### REAL HOME corrected rerun

| Metric | none | LagLens |
|---|---:|---:|
| Idle RTT median | 20.8 ms | 20.8 ms |
| Load RTT p50 | 100-250 ms | 21-27 ms |
| Load RTT p95 | 220 ms | 27 ms |
| Load RTT p99 | 300 ms | 35 ms |
| Added latency p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

Approximate per-run added p95 and goodput were: none run 1 about 180 ms and 38.0 Mbps, none run 2 about 220 ms and 38.4 Mbps, LagLens run 1 about 5 ms and 34.1 Mbps, and LagLens run 2 about 7 ms and 34.5 Mbps. The canonical record is [`REAL_HOME_RESULTS.md`](REAL_HOME_RESULTS.md). Existing EMULATED values below are unchanged.

## What it does
- **Monitor:** conntrack flows, `tc` queue stats, `iw` station data, ping/irtt probes.
- **Classify:** five traffic classes (voice, game, video, bulk, best effort) from flow features, with a confidence score and abstain. A user can correct a class.
- **Locate:** verdicts LINE_DOWN, LINE_UP, HOME_UPLOADER, WIFI_STATION, ISP_PATH, NONE, each with evidence.
- **Act:** CAKE + IFB + nft marks, rate follows the measured line rate, host moved to Bulk, time-limited boosts.
- **Stay safe:** verify-or-rollback, back-off after repeated rollbacks, safe mode on errors or signals, `--reset` removes only what LagLens created.
- **Explain:** a plain-language Lag Report per decision, a JSON-lines decision log and a localhost dashboard.

Feature-by-feature status and evidence: [`FEATURES.md`](FEATURES.md).

## Quick start
Needs a Linux machine (we used an Ubuntu VM). Full steps and versions: [`SETUP.md`](SETUP.md).
```bash
scripts/test.sh                                   # unit tests, no root
python3 -m laglens --replay fixtures/sample_decisions.jsonl   # dashboard replay, http://127.0.0.1:8080
sudo ./lab/demo.sh                                # EMULATED demo: reset, condition, evidence, report
sudo ./lab/run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 3
python3 analysis/summarize_matrix.py results/<date>
```
Reset everything LagLens created: `deploy/reset.sh` or `python3 -m laglens --reset`.

## Results (all EMULATED, 100/20 Mbps, base RTT 10 ms, inside a VM)
Arms: `none` = no queue management, `static` = fixed CAKE at 90% of the line, `laglens` = the daemon. Values are medians. Source files are in the last column.

| Scenario | N | Result | Source |
|---|---|---|---|
| S1 ISO download during a call | 3 | Added latency p95: none 493.0 ms, static about 0 ms (-1.0), laglens about 0 ms (-1.0). Goodput: none 95.5, static 85.8, laglens 85.8 Mbps (laglens 89.8% of none, below the 90% target). LagLens equals static CAKE here | `results_n3/20261212/REPORT.md` |
| S2 line drops 100 to 20 Mbps | 3 | Settle time: laglens 2.0 s, static and none never settled. Added p95 after the drop: laglens 0.1, none 498.9, static 499.8 ms. Goodput: laglens 30.7, static 45.8, none 49.6 Mbps (the cost of following the line) | `results_s2ts/20261212/REPORT.md` and `.../S2/<arm>/run*/summary.json` |
| S3 three TVs + a game | 3 | LagLens equals static. The `none` arm shows only 11.7 ms game added p95, so this scenario does not separate the arms much | `results_s3/20261212/REPORT.md` |
| F locator fault bench (laglens arm only) | 1 | LINE_DOWN and ISP_PATH detected (precision and recall 1.00, 0.1 s and 0.2 s). HOME_UPLOADER missed (recall 0.00) | `results_f/20261212/REPORT.md` |
| S1v6 (S1 over IPv6) | 1 | Same pattern as S1: none 493.5 ms, static -1.9, laglens -1.0 ms added p95; goodput laglens 89.9% of none, below the 90% target. N=1 says nothing about laglens vs static | `results_s1v6/20261212/REPORT.md` |
| Classifier, rules vs LightGBM (generator traffic) | 6 folds | Macro-F1: rules 0.458, LightGBM 0.871, LightGBM without `remote_port` 0.595 | `results/ml/report.md` |

## Limitations (stated, not hidden)
- **Separate evidence sets.** The EMULATED tables above remain lab-only. The corrected REAL HOME rerun is reported separately. The earlier 13 Dec quick attempt had a failed load capture with 0.0 Mbps goodput in every run and is superseded by the corrected successful rerun.
- **LagLens equals static CAKE in S1, S1v6 and S3.** The gain over a fixed CAKE shows only when the line rate changes (S2), and it costs goodput (30.7 vs 45.8 Mbps).
- **Goodput:** laglens is at 89.8% (S1) and 89.9% (S1v6, N=1) of the `none` arm, below the 90% target.
- **Locator:** HOME_UPLOADER was missed in the N=1 bench. WIFI_STATION cannot be injected in a namespace lab and is not measured.
- **Classifier:** trained and scored on generator traffic, not real devices. Without the `remote_port` feature macro-F1 falls to 0.595, so part of the score depends on ports.
- **Wi-Fi airtime control:** needs a supported AP or driver. On this hardware the level is PARTIAL: locate and advise only.
- **VM noise:** all latency numbers include VM timing noise. Added latency can be slightly negative (about -1 ms) because the idle median is subtracted. The cause is UNVERIFIED.
- Anything we did not run is marked UNVERIFIED in `SETUP.md` and `LICENSES.md`.

## Folder map
| Path | What |
|---|---|
| `laglens/` | The daemon (stdlib only): `sense/` `parsers/` `brain/` (estimator, classifier, locator, report) `act/` (enforcer, policy, verify, probe) `net/` `ui/` `core/` |
| `lab/`, `scenarios/` | EMULATED testbed (namespaces), matrix runner, demo, scenario definitions S1 to S5, F, S1v6 |
| `deploy/` | Gateway setup, VM gate, reset script, systemd unit |
| `ml/`, `results/ml/` | Traffic generators, flow recorder, training and evaluation; classifier report |
| `analysis/` | Summary tables, charts, anonymiser |
| `results_n3/`, `results_s2ts/`, `results_s3/`, `results_f/`, `results_s1v6/`, `results/` | Committed EMULATED run folders with `REPORT.md` |
| `tests/`, `fixtures/` | Unit tests and synthetic tool outputs (documentation IPs and MACs only) |
| `configs/` | `lab.json`, `home_pc.json` (template; real values go in git-ignored `*.local.json`) |
| `clients/` | Role scripts for test devices and the ESP32 sketch |
| `deck/`, `video/` | Round 2 deck and video scripts (video clips are git-ignored) |
| `docs/` | Product design, interfaces, test plan, security, real-home procedures, and references |

## Safety and privacy
No payload decryption or storage. Commands are argv lists with validated inputs. LagLens touches only its own `inet laglens` nft table, its IFBs, its ip rule and its qdiscs. The dashboard binds to localhost by default and needs a token off localhost. Real IPs and MACs stay in git-ignored local configs. Details: `docs/09_SECURITY.md`.

## Licences
Third-party tools and their licences: [`LICENSES.md`](LICENSES.md) (UNVERIFIED offline). LagLens's own licence is not decided yet.

## Documentation and evidence
- Product capabilities and evidence: [`FEATURES.md`](FEATURES.md)
- Setup and verification: [`SETUP.md`](SETUP.md)
- REAL HOME measurements: [`REAL_HOME_RESULTS.md`](REAL_HOME_RESULTS.md)
- Results and artifact checks: [`EVIDENCE_VERIFICATION.md`](EVIDENCE_VERIFICATION.md)
- Test protocol: [`docs/04_TEST_PLAN.md`](docs/04_TEST_PLAN.md)
- Security and privacy: [`docs/09_SECURITY.md`](docs/09_SECURITY.md)
- Presentation and video assets: [`deck/`](deck/) and [`video/`](video/)
- Third-party licensing: [`LICENSES.md`](LICENSES.md)
