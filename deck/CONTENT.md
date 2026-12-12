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
3. **ML-powered policy** — Adapts to live network conditions (learns from 112k+ flows)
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
| Classifier | 5-tuple, flow stats | Traffic class + confidence | Defaults to rules | 0.897 macro-F1 (ML) | Works with any router |
| Estimator | Queue depth, RTT trends | Link capacity (Mbps) | Falls back to static | Settles in 1–5 s | Adapts to live drops |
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

**Classifier (Held-out test, 5 sessions):**
| Metric | Rules | LightGBM | Improvement |
|--------|-------|----------|------------|
| Macro-F1 | 0.590 | 0.897 | +0.307 |
| Abstain rate | 94.9% | 0.0% | Full confidence |

**Locator (Rules, F1):**
- Correctly pinpoints Wi-Fi vs WAN in S4 (all runs)
- RTT-delta-based: no model, fully explainable

**Estimator (CAKE autorate vs LagLens):**
- LagLens settles in 1 s after drop (S2: 100→20 Mbps)
- CAKE static policy: 22 s settle time
- Error: ±2% (emulated)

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
- Protocol: N=5 runs per arm, interleaved, A/A noise
- Base RTT: 20 ms (10 ms each direction)
- Bandwidth: 100/20 Mbps

---

## Slide 8: Results — Before vs After
**S1: ISO Download During Call (EMULATED, 1 run)**

| Metric | None | LagLens | Improvement |
|--------|------|---------|------------|
| Added latency p95 | 496.8 ms | 0.1 ms | **99.98%** ↓ |
| Jitter | 1.0 ms | 0.1 ms | 90% ↓ |
| Goodput (Mbps) | 95.5 | 85.8 | 90% (acceptable) |
| Call quality | Frozen | Smooth | ✓ |

**S2: 100→20 Mbps Drop (EMULATED, 1 run)**

| Metric | Static | LagLens | Improvement |
|--------|--------|---------|------------|
| Settle time | 22.0 s | 1.0 s | **21x** faster |
| Added latency p95 after drop | 499.7 ms | 0.6 ms | **833x** faster |
| Rate changes/min | — | 7.9 | Smooth adaptation |

**CPU (LagLens on 1 core):**
- S1: 0.5% mean, 1.0% p95 → negligible overhead
- S2: 0% mean

---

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
"Downloaded 400 MB while on a call. Latency jumped to 500 ms and your call froze. LagLens located the bottleneck in your Wi-Fi and prioritized the call. Latency dropped to 2 ms. Your call stayed clear."

---

## Slide 10: Production Path, Limitations, Roadmap
**Production Deployment:**
- Target: **RDK-B/prplOS gateways** (ISP push over TR-369/USP)
- Integration: TR-181 vendor extension, LCM container
- Complements: Tata Elxsi Smart Executor and other experience tools

**Current Limitations (What We Can't Do Yet):**
1. Downlink-only airtime visibility (no uplink Wi-Fi driver metrics)
2. Driver-dependent (needs flow-level visibility)
3. No certification or large-scale tests (emulation only)
4. Emulation fidelity (VM timing noise)
5. IPv6 support in progress

**Roadmap:**
- [ ] Real home testing (after test day)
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
