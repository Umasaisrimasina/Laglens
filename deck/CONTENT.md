# Deck Content (10 slides) — Fill this, then design in PowerPoint

## Slide 1: Title + Claim
**Main title:** LagLens  
**Claim:** "Finds where lag comes from and fixes it at the source"

**Team:**
- Uma Sai Sri Masina (Team Lead) · 2023000511 · B.Tech CSE (Cyber Security), 4th year
- Movva Chenna Kesav · 2023000452 · B.Tech CSE (AI & ML), 4th year
- GITAM (Gandhi Institute of Technology and Management), Visakhapatnam

---

## Slide 2: Problem
**Headline:** Mixed home traffic causes queues, delays, and frozen calls

**Key points:**
- Home networks carry mixed traffic (voice calls, video streams, downloads, gaming)
- Big queues → unpredictable latency and jitter
- Static QoS rules can't adapt to changing conditions
- Wi-Fi is often the bottleneck (41/47 homes, BLADE NSDI 2026)
- ~13.7 M Indian 5G-FWA homes on variable links (TRAI, Oct 2026)

**Visual:** Screenshot or diagram showing a call freezing during download

---

## Slide 3: Solution + What's New
**The Loop:** Monitor → Understand → Locate → Decide → Adapt → Verify → Explain

**5 Differentiators:**
1. **Real-time flow classification** — Identifies traffic class (voice, video, bulk, etc.) without decryption
2. **Bottleneck localization** — Pinpoints where lag originates (Wi-Fi, WAN link, gateway)
3. **ML-powered policy** — Adapts to live network conditions (LightGBM classifier trained on generator sessions, EMULATED)
4. **Safety-first enforcement** — Rollback, TTLs, safe mode, no starvation
5. **User control** — Boost intent ("protect my call 30 min"), automatic expiry

---

## Slide 4: Architecture (Device, Edge, Network, Data, Analytics, UI)
**Device Layer:** ESP32 Wi-Fi monitor + client apps (voice, video, gaming, bulk transfer)

**Edge (Gateway):**
- Collector: captures NetFlow, decision logs
- Classifier: ML (LightGBM) + rules baseline
- Locator: pinpoints bottleneck (Wi-Fi vs WAN link)
- Policy engine: decides QoS actions
- Enforcer: applies Linux tc (traffic control)
- Verifier: measures outcome

**Network:**
- WAN-1: Jio (home ISP)
- WAN-2: SIM (cellular backup)
- Wi-Fi AP (monitored via ESP32)

**Data:** Decision log (JSON), flow CSV, results DB

**Analytics:** Estimator, LightGBM classifier, locator, report generator

**UI:** Dashboard + `/api/intent/boost` endpoint

---

## Slide 5: Modules + Safety
**Module Table:**

| Module | Input | Output | Failure | Success | Capability |
|--------|-------|--------|---------|---------|------------|
| Classifier | 5-tuple, flow stats | Traffic class + confidence | Defaults to rules | 0.871 macro-F1 with remote_port, 0.595 without (EMULATED, LOSO, 6 folds) | Works with any router |
| Estimator | Queue depth, RTT trends | Link capacity (Mbps) | Falls back to static | Error 2.0 % median (EMULATED, N=3) | Adapts to live drops |
| Locator | RTT by interface | Bottleneck (Wi-Fi/WAN) | Assumes WAN | Pinpoints with RTT delta | No extra hardware |
| Policy | Class, intent, capacity | QoS action (htb qdisc) | Safe mode (bypass) | Preserves min rates | Per-class floors |
| Enforcer | Policy | Linux tc commands | Rollback on error | Zero starvation | Open ecosystem |

**Safety Guarantees:**
- **Rollback:** Reset with `--reset` removes all rules and decision logs
- **TTLs:** Every policy action expires after 30 min
- **Safe mode:** Bypass LagLens on any anomaly
- **No starvation:** CAKE queue discipline + bulk traffic guard (S3)

---

## Slide 6: AI vs Deterministic Baseline

**Classifier (EMULATED, generator labels, 30 sessions, leave-one-session-out, 6 folds):**
| Variant | Macro-F1 (range over folds) | Abstain rate |
|---------|-----------------------------|--------------|
| Rules | 0.458 (0.351-0.590) | not reported here |
| LightGBM, all features | 0.871 (0.691-0.950) | 0.056 |
| LightGBM, without remote_port | 0.595 (0.515-0.631) | 0.928 |

- Most of the ML lead comes from remote_port. Without it, LightGBM (0.595) is only above rules (0.458) with 92.8% of flows abstained.
- Fold 4 (voice on a non-standard port): voice F1 0.000 with the port, 0.753 without.
- Rules also read the port and were not ablated.
- An earlier single split (5 held-out sessions) gave 0.897 vs 0.590. That is optimistic and is not the result.

**Locator (Rules):**
- RTT-delta-based: no model, fully explainable
- S4 (Wi-Fi vs WAN) is not measured. Fault bench F (N=1, EMULATED): LINE_DOWN and ISP_PATH detected, HOME_UPLOADER missed. No accuracy claim.

**Estimator (LagLens, S2 100 to 20 Mbps, EMULATED, N=3):**
- Capacity estimate error 2.0 % median (range 1.9-2.0 %)
- Settle time 2.0 s (2.0-2.0), measured from per-probe timestamps (`results_s2ts/20261212/REPORT.md`).

---

## Slide 7: Prototype + Testbed
**Real Hardware:**
- PC (Ubuntu 24.04) as gateway
- 2 laptops (macOS) as clients (voice, video)
- Vivobook (Windows) as backup
- Galaxy S24 (Android) for mobile testing
- ESP32 Wi-Fi monitor
- 2 ISPs + home Wi-Fi AP

**Lab Testbed (Emulated):**
- Network namespaces (Linux tc, nft)
- Scenarios: S1 (download+call), S2 (drop), S3 (starvation), S4 (Wi-Fi), S5 (mix)
- Protocol: N=3 runs per arm (none, static, laglens). Only S1 and S2 are in the N=3 matrix.
- Base RTT: 10 ms
- Bandwidth: 100/20 Mbps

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

**Approximate per-run added p95 and goodput:**
- None run 1: about 180 ms and 38.0 Mbps
- None run 2: about 220 ms and 38.4 Mbps
- LagLens run 1: about 5 ms and 34.1 Mbps
- LagLens run 2: about 7 ms and 34.5 Mbps

---

## Slide 8: Results (EMULATED; S1, S2, S3 N=3 per arm; F and S1v6 N=1)
**Setup:** EMULATED (netns testbed, generator traffic), N=3 runs per arm, base RTT 10 ms, 100/20 Mbps. Arms: none, static CAKE, laglens. These emulated results are separate from the REAL HOME result on slide 7.

**S1: ISO Download During Call (EMULATED, N=3)**

| Metric | None | Static CAKE | LagLens |
|--------|------|-------------|---------|
| Added latency p95 | 493.0 ms | -1.0 ms | -1.0 ms |
| Goodput (Mbps) | 95.5 | 85.8 | 85.8 |
| Goodput vs none | 100% | 89.8-89.9% | 89.8-89.9% |

- LagLens equals static CAKE in S1. No advantage over static is claimed.
- Goodput is just below the 90% target.
- Both CAKE arms remove the added latency compared with none.

**S2: 100 to 20 Mbps Drop (EMULATED, N=3)**

| Metric | None | Static CAKE | LagLens |
|--------|------|-------------|---------|
| Settle time | never (3/3) | never (3/3) | 2.0 s (2.0-2.0) |
| Added latency p95 after drop | 498.9 ms | 499.8 ms | 0.1 ms |
| Goodput (Mbps) | 49.6 / 49.7 / 49.4 | 45.8 (all 3) | 30.7 (all 3) |
| Estimator error (median) | n/a | n/a | 2.0 % (1.9-2.0) |
| Rate changes/min | n/a | n/a | 7.9 (7.8-7.9) |

- LagLens keeps latency low after the drop where static CAKE does not.
- The cost is goodput: about a third lower than static CAKE (30.7 vs 45.8 Mbps).
- Settle time comes from per-probe timestamps (`results_s2ts/20261212/REPORT.md`). Static CAKE and none never settle after the drop; LagLens settles in 2.0 s. Earlier index-based values were artifacts and are superseded.

**What did not favour us:**
- S1: LagLens is the same as static CAKE, and goodput is below the 90% target.
- S2: the latency gain costs about a third of static's goodput.
- ML: the lead over rules depends on remote_port (0.871 with, 0.595 without).
- Negative added latency (-1.0 ms) has an UNVERIFIED cause.
- S3 (N=3): laglens 0.5 to 1.6 ms and static 0.9 to 1.8 ms overlap; the none arm shows only 11.7 ms, so little queue built. No win over static is claimed.
- F (N=1): the locator missed HOME_UPLOADER (recall 0.00).
- S1v6 (N=1): goodput 84.7 / 94.2 = 89.9% of none, below the 90% target.
- All results on this slide are emulated. The separate REAL HOME result is on slide 7. S4 and S5 are not measured.

**S3: 3 TVs + game (EMULATED, N=3, `results_s3/20261212/REPORT.md`)**

| Metric | None | Static CAKE | LagLens |
|--------|------|-------------|---------|
| Game added latency p95 | 11.7 ms | 1.0 ms | 0.6 ms |
| TV goodput each | 33.5 Mbps | 33.5 Mbps | 33.5 Mbps |
| Jain / starvation | 1.000 / no | 1.000 / no | 1.000 / no |

Light-load multi-client fairness check, not a bufferbloat result.

**F: locator fault bench (EMULATED, N=1, LagLens arm, `results_f/20261212/REPORT.md`)**: LINE_DOWN precision, recall, F1 1.00, 0.1 s; ISP_PATH 1.00 each, 0.2 s; HOME_UPLOADER recall 0.00 (missed). WIFI_STATION not injectable in netns. Per-kind detections, not an accuracy claim.

**S1v6: S1 over IPv6 (EMULATED, N=1 per arm, `results_s1v6/20261212/REPORT.md`)**: added p95 none 493.5 ms, static -1.9, LagLens -1.0 (about 0; cause of negative sign UNVERIFIED). Goodput 94.2 / 84.6 / 84.7 Mbps. Shows IPv6 enforcement works in the lab.

## Slide 9: Dashboard + Intent + Lag Report
**Dashboard Screenshot (highlight):**
- Real-time latency, jitter, loss, throughput, queue depth, fairness
- Decision timeline (classify → locate → decide → enforce)
- Per-class metrics (voice, video, bulk, gaming, best-effort)
- Color-coded: green (healthy), yellow (high queue), red (overloaded)

**Boost Intent:**
- Button: "Protect my call for 30 min"
- Countdown timer
- Auto-rollback after 30 min
- Safe-mode badge if anomaly detected

**Lag Report Sentence (auto-generated):**
"Downloaded 400 MB while on a call. Latency jumped to 500 ms and your call froze. LagLens located the bottleneck in your Wi-Fi and prioritized the call. Your call stayed clear." (Example wording only. Not a measured result.)

---

## Slide 10: Production Path, Limitations, Roadmap
**Production Deployment:**
- Target: **RDK-B/prplOS gateways** (ISP push over TR-369/USP)
- Integration: TR-181 vendor extension, LCM container
- Complements: Tata Elxsi Smart Executor and other experience tools

**Current Limitations (What We Can't Do Yet):**
1. Downlink-only airtime visibility (no uplink Wi-Fi driver metrics)
2. Driver-dependent (needs flow-level visibility)
3. No certification or large-scale tests; the REAL HOME result is N=2 per arm
4. Emulation fidelity (VM timing noise)
5. IPv6 enforcement: S1v6 lab run, EMULATED, N=1

**Roadmap:**
- [ ] Expand real-home testing beyond N=2 per arm
- [ ] Uplink Wi-Fi monitoring via driver hooks
- [ ] Uplink QoS enforcement
- [ ] 10 Gbps line-rate support
- [ ] Multi-gateway coordination

**Repo:** [Link to GitHub]

---

## Notes for Presenter
- Use **measured numbers only** from results/ folder
- Every number must have its label (EMULATED / REAL) and N (number of runs)
- Color: navy `0B3A66` / brand blue `008ED0` / orange `E87A12` for "new"
- Font: Calibri throughout
- Slides 4, 6, 8, 9 need visuals (diagrams, charts, screenshots)
- Video will show the working prototype; slides provide structure
