# 04 · Test plan: scenarios, arms, metrics, protocol, report

This covers two brief deliverables:
- **"automated baseline-versus-optimized experiments"**;
- **"scripted demonstration that can reset the environment, introduce the selected condition, collect evidence and generate a result report"**.

It also covers every evaluation criterion: classification and link-estimation accuracy, latency/jitter/loss reduction, fairness and no starvation, adaptation speed and stability, CPU overhead, reproducibility.

## 1. Environments

| Label | Where | Used for |
|---|---|---|
| **EMULATED** (simulated) | Ubuntu VM (UTM on the Mac, or the PC's VM), network namespaces (`lab/testbed.sh`), line impairments by `tbf` + `netem` | S1–S3 (+S5 ☆), locator fault bench, ML data |
| **REAL HOME** | The gateway VM (PROPOSED: the Mac's UTM Ubuntu VM with USB-LAN adapters, UNVERIFIED; the original plan was the PC's VM) **with real client traffic crossing it** (VM gate G1–G7 passed, `docs/01` §1), Kesav's **Airtel router** (40 Mbps plan, upload to be measured) and/or the Galaxy M35 Airtel SIM, wired Windows laptops | S1 (short), S5 only if two WANs are verified. **S4 is NOT TESTED** (no ESP32, no Wi-Fi AP on the LagLens LAN side) |

*Update 12 Dec 2026:* no PC, no ESP32-S3. Real-run line rates must be re-measured on the 40 Mbps Airtel line; emulated results used 100/20 Mbps. Details: `docs/01` §0.

**Label rules.** EMULATED and REAL HOME results go in separate REPORT tables and separate charts; never mix them in one row. A run on the PC that did not pass the VM gate (client traffic not proven to cross the VM, or shaping not biting) is labelled **EMULATED** or "observation only", never REAL HOME. Skipped experiments are listed with the reason (e.g. "autorate arm skipped: not working within the 30-min cap, D6")

Every run writes a `manifest.txt` with the kernel, tool versions, the exact impairment commands, seed, date and label.

## 2. Arms (what we compare)

| Arm | What runs on the router |
|---|---|
| `none` | Plain forwarding (bloated ISP FIFO): the "today" baseline |
| `static` | CAKE diffserv4 at 90% of the line (testbed `cake` mode): best static open QoS |
| `autorate` ☆ | `static` + **cake-autorate** (lynxthecat/cake-autorate; record the commit hash in the manifest), the deterministic adaptive baseline. **D6:** attempt in the VM for at most 30 minutes; if it does not run, skip the arm and document the reason in REPORT and `HANDOFF.md` |
| `laglens` | LagLens daemon (`configs/lab.json`), level ADDON (lab) or FULL/PARTIAL (home) |
| `none-AA` | `none` run twice back to back: measures the noise floor |

## 3. Scenarios

| # | Name | Setup and condition | Primary metrics |
|---|---|---|---|
| **S1** | ISO download during a call | Line 100/20 Mbps, base RTT 20 ms. Call probe = `irtt` (UDP, 20 ms interval, 160 B) or `ping -i 0.02` fallback. Load = `iperf3 -R -P 4 -t 30` | Probe added latency p50/p95/p99, jitter, loss; download goodput |
| **S2** | Line drops 100 → 20 Mbps | Probe + load running; at t = 10 s `testbed.sh step 20mbit`; at t = 40 s back to 100 | **Settle time**, overshoot, added latency after the drop; estimator error vs the true rate |
| **S3** | 3 TVs + a game | Extend the testbed with client namespaces `tv1–tv3`, `game` on a LAN bridge (spec 06, task 2). TVs: DASH-like chunks (`iperf3 -R -n 4M` every 4 s, ~8 Mbps each). Game: UDP 60 pps, 100 B, both ways | Game added latency p95, TV goodput each, **Jain** over TVs, starvation check |
| **S4** | **NOT TESTED (no ESP32, no Wi-Fi AP on the LagLens side).** Wi-Fi airtime hog (REAL HOME) | Fast client (5 GHz) runs the call probe + a download; ESP32 forced to 802.11b runs a continuous download | Fast client's home-leg RTT and throughput, before/after the `AIRTIME` action (FULL) or locate + advice (PARTIAL) |
| **S5** ☆ | Second connection (conditional, D5) | Real only if Topology B is verified by Fri 11 Dec 22:00 (else future work; the lab `isp2` version may still run as EMULATED). WAN-1 = Airtel router. Topology B (real) or a 2nd ISP namespace (lab). WAN-1 delay rises with bulk on it; WAN-2 idle | Bulk moved to WAN-2 (new connections), call latency on WAN-1 |
| **F** | Locator fault bench | One script injects in sequence, with ground-truth timestamps: download bulk → LINE_DOWN; host upload → HOME_UPLOADER; rate drop → LINE_DOWN; `netem` +80 ms with no load → ISP_PATH; (real) Wi-Fi hog → WIFI_STATION | **Locator precision/recall/F1** (match within 3 s), time to the right verdict |

## 4. Run protocol (`lab/run_matrix.sh`)

For each scenario × arm × run k = 1…5:
1. **Reset:** `testbed.sh down && up`, then set the arm.
2. **Idle** 10 s probe.
3. **Condition** 30 s (S2: 50 s).
4. **Collect:** probe file, iperf3 JSON, `tc -s qdisc`, plus `decisions.jsonl` (laglens arm).
5. **Summarise:** `summarize.py`.

- Fixed seeds for any randomised start offsets. Runs are interleaved by arm (none, static, laglens, none, …) so slow drift hits all arms equally.
- Total ≈ 3 scenarios × 4 arms × 5 runs × ~1 min ≈ **60–75 min**, scripted.
- **Reliability:** a failed run is retried (`--retries N`, default 1, max 5; none for a skipped arm or a usage error). Every failed attempt is kept as `<run>.failed-HHMMSS`; result dirs are never overwritten. A non-zero iperf3 or a laglens daemon that exits early or non-zero marks the run `status=failed`, and the failure path clears router qdiscs/IFB and stops the daemon and loads (Linux behaviour UNVERIFIED on the VM).
- `lab/demo.sh` = one short S1 + S2 with the dashboard open: **reset → condition → collect → report** (a brief deliverable).

## 5. ML data generators (EMULATED sessions, `label_source=generator`)

| Class | Generator (in the lab) | Note |
|---|---|---|
| voice | `irtt client -i 20ms -l 160` (UDP), **half the sessions on random ports** | So port rules can't trivially win; ML must use timing and size |
| game | UDP 50–70 pps, 80–120 B both ways (`iperf3 -u -b 50K -l 100` or a small Python sender), random ports | |
| video | DASH-like: loop `iperf3 -R -n 3M` then `sleep 2–4` (bursty), port 443 and random | |
| bulk | `iperf3 -R -P 2 -t 60` | |
| best_effort | Short bursts `iperf3 -n 200K` with random gaps | |

- At least **6 sessions per class**, 2–5 min each.
- Real-app sessions (`label_source=app`, REAL HOME: Meet/Zoom call, YouTube, a game, a big download) are added if time allows.
- **Split by session**, never by row.

## 6. Metrics: exact definitions

| Metric | Definition |
|---|---|
| Added latency (p50/p95/p99) | Probe RTT percentile under load − **median idle RTT** of the same run |
| Jitter | Mean absolute difference of consecutive probe RTTs (under load) |
| Loss | Lost probes / sent probes (%) |
| Goodput | iperf3 `end.sum_received.bits_per_second` (Mbps) |
| Settle time (S2) | Seconds from the rate step until the rolling-1 s p95 probe RTT ≤ idle median + 30 ms **and stays there 5 s**, finishing before the line is restored. Time comes from per-probe `ping -D` timestamps (`load_rtt_ts.txt`), not from the sample index; runs without them report n/a |
| Estimator error (S2) | Mean absolute % error of the shaped rate vs the true line rate × 0.9, after settling; time to within 10% |
| Jain fairness (S3) | `(Σx)² / (n·Σx²)` over TV goodputs (1.0 = perfectly fair) |
| Starvation | Any backlogged tin or host with < 5% of its fair share for > 5 s → **fail** |
| Stability | Rate changes per minute; rollbacks per minute; verdict flaps (changes within 10 s) |
| CPU overhead | LagLens process CPU % (mean, p95) during runs, on the i7-8700 (1 core = 100%) |
| Classifier | Macro-F1, per-class F1, abstain rate, rules (baseline) vs LightGBM (D7), held-out sessions |
| Locator | Precision/recall/F1 per verdict kind on the fault bench; median time to the right verdict |
| Responsiveness (RPM) | `60000 / median loaded RTT` (simplified, labelled as such); optional `goresponsiveness` run |

## 7. REPORT.md tables (filled by `analysis/summarize_matrix.py`)

```
S1 · ISO download during a call (EMULATED, 100/20 Mbps, base RTT 20 ms, N=5, median [min–max])
| Arm | Added latency p95 (ms) | p99 | Jitter (ms) | Loss % | Goodput (Mbps) | RPM |
S2 · 100→20 Mbps drop (N=5)
| Arm | Settle time (s) | Added latency p95 after drop | Estimator error % | Rate changes/min |
S3 · 3 TVs + game (N=5)
| Arm | Game added latency p95 | TV goodput each | Jain | Starvation? |
Locator fault bench (N=…): | Verdict | Precision | Recall | F1 | Median time to verdict |
Classifier (held-out sessions): | Method | Macro-F1 | Abstain % | ms/prediction |
CPU: | Scenario | LagLens CPU % mean / p95 |
REAL HOME (separate from the EMULATED tables): | Scenario | Arm | WAN (fibre/SIM) | Added latency p95 | Goodput | N | Data used (MB, cumulative per SIM) |
Skipped/future work: | Item | Reason |
Results that don't favour us: …
```

## 8. Pass/fail targets (targets, not claims, until measured)

- S1: laglens added latency p95 **< 30 ms**, goodput ≥ 90% of `none`.
- S2: settle **< 5 s**, better than `static` (which can't follow a drop).
- S3: game p95 < 30 ms, Jain ≥ 0.9, no starvation.
- Locator F1 ≥ 0.8.
- ML macro-F1 > rules on port-agnostic sessions. If not, we say so.
- CPU < 5% of one core.

## 9. Real-home data budget (D17)

- **Hard limit: 2 GB per SIM per test day**, cumulative, enforced separately for each SIM (each SIM has its own 2 GB; now mainly the Airtel SIM in the Galaxy M35). A new run never gets a fresh allowance.
- **Where heavy runs go:** data-intensive experiments (full S1 repeats, big downloads, ML sessions) run on the **Airtel fixed line** or in the EMULATED lab (which uses no mobile data). SIMs are for essential mobile-WAN tests only.
- **Usage monitor:** `results/<date>/data_usage.csv` with columns `time, sim, run_id, run_mb, cumulative_mb`. The run script (spec 06) reads the byte counters of the WAN interface (`/sys/class/net/<wan>/statistics/{rx,tx}_bytes`) before and after each SIM run and appends a row; the phone's own data counter is the cross-check at the start of the day.
- **Stop-before-limit rule:** before each SIM run, `cumulative_mb + planned_mb` must stay at or below **1600 MB** (about 20% margin for uplink, probes and retries); otherwise the run does not start. During a run, the script aborts the load when the interface counter shows the run budget is used up.
- **Short controlled runs:** cap every real run with `iperf3 -t`/`-n` and `--bitrate`, about 2 min each.
- **Planning example:** at 40 Mbit/s a 2-minute download is about 600 MB, so one SIM fits roughly three such runs per day. Plan the real matrix accordingly (for example 1 SIM-based S1 run per arm at reduced rate), and move the rest to fibre.


## 10. Remaining Linux validation (all UNVERIFIED until pasted)

Run on the VM (Ubuntu, user `uma`, repo `/home/uma/Laglens`, testbed up with `sudo ./lab/testbed.sh up`). Everything here is EMULATED, SMOKE ONLY, and **UNVERIFIED until the output is pasted**: the Mac only checks script syntax and shell structure. Each command is one line. Each command that reads `$D` sets it on the same line, because every run creates a new dir (a same-second rerun gets a `-2` suffix, hence the `*-fault-laglens*` globs).

1. **Long fault regression.**
   `cd /home/uma/Laglens && sudo OUT=results LOAD_S=420 STEP_AT=20 STEP_BACK_AT=60 ./lab/fault_inject.sh`
   Then: `D=$(ls -d results/*-fault-laglens* | tail -1); cat $D/stability.json`
   Expect: `regain_target_kbit` 72000 (cap 90000 x 0.8), `rate_sources.policy` about 0, manifest ends `status=ok`. With `STEP_BACK_AT=60` the windowed fields cover only the 40 s between the cut and the step-back, so judge the 360 s after the step-back from the `_total` fields: `max_rate_kbit_total` <= 90000, `rate_events_total` small (no sawtooth), `policy_cuts_after_estimator_cut_total` 0 and `final_rate_vs_cap` near the cap. When the estimator absorbs the step and there is no kept policy cut, `keep_found` is `false` but the report still carries `anchor_kind` (`estimator_settled`, `step` or `start`) and still includes the `_total` and recovery fields, so the 360 s after the step-back is still judged from the `_total` fields. `time_to_regain_s` may be null: the regain back-off (docs/02 5.5, up to `probe_wait_max` steps) can exceed 360 s after one failed probe, which is not a bug; lengthen `LOAD_S` to see a number.

2. **Loaded upload.** `STEP_DIR=up` shapes the ISP upload with `isp_line`, which leaves a netem root on `ll-isp i1` alone (netem stays root, no ISP-side upload shaping). On the normal testbed it is therefore refused, which is the first command to try:
   `sudo OUT=results LOAD_DIR=up STEP_DIR=up STEP_TO=10mbit ./lab/fault_inject.sh; echo exit=$?`
   Expect exit 1 and `STEP_DIR=up cannot shape the ISP upload: netem is the root on ll-isp i1`, no run dir. The supported loaded-upload run is the simultaneous one (download steps, upload loaded too):
   `sudo OUT=results LOAD_DIR=both ./lab/fault_inject.sh`
   Then: `D=$(ls -d results/*-fault-laglens* | tail -1); cat $D/stability.json $D/stability_other.json`
   Expect `upload.json` and `download.json` both present, `stability.json` with `"dir": "down"`, `stability_other.json` with `"dir": "up"`, `"loaded": true` and its `rate_events` count (upload rate events under load), manifest line with `LOAD_DIR=both STEP_DIR=down`, `status=ok`.
   **Limit:** the ISP has no upload shaper on this testbed, so upload congestion detection, cut and regain remain untested on the VM. `LOAD_DIR=both` shows only that a simultaneous upload load does not disturb the download estimator and that the upload estimator stays quiet (its `rate_events` count). The Mac closed-loop upload scenarios use a simulated link model, not VM evidence.

3. **Daemon nft refresh through real marks.**
   `sudo OUT=results ./lab/mark_check.sh`
   Then: `D=$(ls -d results/*-markcheck-laglens* | tail -1); cat $D/mark_check.json; tail -n 12 $D/mark_samples.txt`
   Expect `"ok": true`, `bulk_elements` >= 1, `refresh_evidence` naming an element still present after >= 62 s with expires >= 55 s (the "expires rose again" path almost never fires with a 1 s tick), `error_events` 0, `status=ok`. The daemon refreshes every tick, so `expires` stays between about 58 and 59 s instead of falling to 0. Default `LOAD_S` is 100 so the 62 s span fits after the element is first seen; samples taken before the daemon creates its table are ignored.
   Boost path: `sudo OUT=results BOOST=1 ./lab/mark_check.sh`, then `D=$(ls -d results/*-markcheck-laglens* | tail -1); cat $D/boost_response.json $D/boost_samples.txt | tail -n 20`. Expect `"queued": true`, boost4 showing the client IP with `expires` <= 120 s and falling, `"ok": true`. If the POST fails, `boost_response.json` holds the Python traceback (urllib raises on HTTP errors). The dashboard listens on 127.0.0.1:8080 inside `ll-rtr` only, so the script POSTs from a python snippet run with `ip netns exec ll-rtr`; the token is `LAGLENS_TOKEN=lab-mark-check` (loopback does not require it).

4. **Base RTT guard failure and restore.** Deleting the root qdisc removes the netem delay, so the idle RTT check must fail:
   `sudo ip netns exec ll-isp tc qdisc del dev i1 root`
   `sudo OUT=results IDLE_S=3 LOAD_S=30 STEP_AT=5 ./lab/fault_inject.sh; echo exit=$?`
   Expect exit nonzero, stderr `base RTT check failed: no netem on ll-isp i1 (see .../isp_qdisc_start.txt)`, then `[fault] FAILED: idle RTT check failed`, and `status=failed` in the manifest: `D=$(ls -d results/*-fault-laglens* | tail -1); tail -n 3 $D/manifest.txt`. Evidence stays in the run dir. Restore:
   `sudo ./lab/testbed.sh down`
   `sudo ./lab/testbed.sh up`

5. **stderr and cleanup checks** (after any run above, set `D` to that run dir first, e.g. `D=$(ls -dt results/*-laglens* | head -1)`):
   `grep -rl 'No such file or directory' $D` (expect no output; a `mark_samples.txt` hit is allowed only for samples before the table existed, `mark_check.json` already judges that)
   `ls -l $D` (expect owner `uma uma` on every file)
   `tail -n 20 $D/daemon.log` (expect no traceback)
   `sudo tc -n ll-rtr qdisc show` (expect no `cake` on r1 and no ingress qdisc after the reset)
   `sudo ip -n ll-rtr link show | grep -c ifb` (expect 0)
   `sudo ip netns exec ll-rtr nft list tables` (expect no `inet laglens` after the reset)
