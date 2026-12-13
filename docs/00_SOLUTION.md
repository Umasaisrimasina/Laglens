# LagLens: the solution (single source of truth)

*Team Freaks · TELIPORT Season 4 · Case Study 3 (MCV): Adaptive QoS Engine for Mixed Home Broadband Traffic. Updated 6 Dec 2026 for Round 2 (portal deadline recorded as 13 Dec 2026, 23:59 IST, **UNVERIFIED**; internal target Sun 13 Dec 18:00).*

If any other file disagrees with this one, **this file wins**. The other docs hold the detail:
- research: `research/01`–`10`;
- slide history: `01`–`02`;
- borrow list: `09` / `Freaks_Round2_Borrow_List.xlsx`;
- hardware: `08`;
- day plan: `research/10`.

---

## 1. Problem in one paragraph

One internet connection and one Wi-Fi network carry video calls, games, streaming TVs, big downloads, backups and IoT devices at the same time. When a download starts or the line slows down (very common on Indian 5G/4G home connections), calls freeze and games lag.

Today's routers use **fixed priority rules** ("games first") and **big shared queues**. They can't tell what matters right now, can't tell *where* the delay comes from, and never check whether a change helped.

The delay often isn't the internet line at all: 41 of 47 measured homes hit a Wi-Fi bottleneck [1]. A 2026 study (BLADE, NSDI) also found the home Wi-Fi access point to be the main delay point for real-time apps [2].

## 2. The solution in one paragraph

**LagLens is software for the home gateway that finds where the lag comes from and fixes it at that layer.**

It watches delay per device and per connection, without reading any content. From that it works out which activity each connection is (call, game, video, download) and **locates the bottleneck**: the internet line (download or upload direction), the Wi-Fi (which device), or a device uploading at home. It then acts at that layer:
- priority lanes on the line;
- airtime limits on the Wi-Fi;
- moving a download to a second connection.

Finally it **checks whether the experience improved, keeps the change only if it did, and undoes it otherwise**. AI is used only where it beats a simple rule-based baseline, and every decision is explained in plain English (the "Lag Report").

> **Message:** LagLens doesn't just prioritise internet traffic. It finds what's causing the lag and fixes it at the source.

## 3. How it works: the loop (repeats every second)

```
 MONITOR ──► UNDERSTAND ──► LOCATE ──► DECIDE ──► ADAPT ──► VERIFY ──┐
    ▲                                                                │
    └──────────── keep the change, or undo it (rollback) ◄───────────┘
```

| Step | What it does | How (technology) | AI or rule? |
|---|---|---|---|
| **Monitor** | Delay per device, split into "home side" (Wi-Fi/LAN) and "internet side"; queue delay per lane; Wi-Fi signal/retries/airtime per device; line throughput | Passive split RTT (ePPing / `research/tools/split_rtt.py`), irtt probes, `tc -s qdisc`, `iw station dump`, conntrack | Measurement |
| **Understand** | Recognise each connection's activity from packet sizes and timing only (no decryption) | Features per flow → **LightGBM** classifier with confidence; **abstains** when unsure (traffic stays best-effort); user can correct it | **AI** vs port/packet-rate rules |
| **Locate** *(new)* | Name the bottleneck: line download, line upload, Wi-Fi (device X), or a home uploader | Split RTT + queue stats + Wi-Fi stats → **learned attribution** with confidence | **AI** vs fixed thresholds |
| **Estimate** | Track the line's real speed as it changes (5G/4G/FWA links vary constantly) | Delay-based rate control + **change-point detection** | **AI** vs cake-autorate |
| **Decide** | Choose an action from the location + user intent ("boost my call for 60 min") | Policy engine with guardrails: time limits, max 2 boosts, minimum share for every lane (no starvation) | Rules + intent |
| **Adapt** | Act at the right layer | **Line:** CAKE priority lanes (diffserv4) on both directions (IFB for download), nftables marks. **Wi-Fi:** per-device airtime weight + AQL (mt76), 802.11v steering hint. **Path:** move a bulk flow to the second WAN | Enforcer |
| **Verify** *(new)* | Did the call/game actually get better? | Health check on the same probes (added delay, jitter, RPM, app stats) → keep or **roll back**. A watchdog returns to safe static CAKE on any failure | Rule-based safety |
| **Explain** *(new)* | Lag Report: *"21:04 · Your call lagged (+180 ms). Cause: the laptop's download filled the Jio line. Action: call moved to the Voice lane. Result: +22 ms, kept."* | Fixed templates filled from the decision log (no LLM in Round 2, D8; an LLM rewording is future work and would never change settings) | Templates |

**The spine:** every step writes to one **decision log** (JSON lines). The dashboard, the Lag Report and the results tables all read from it.

## 4. Works with every router: capability levels

The same software probes what the gateway allows at start-up and turns on only those actions.

| Level | Home has | LagLens does |
|---|---|---|
| **Full** | Open gateway (OpenWrt / RDK-B / prplOS) with MediaTek mt76 Wi-Fi, or a vendor Wi-Fi driver that exposes airtime controls | Locate + line fix + Wi-Fi airtime fix + path + verify |
| **Partial** | Operator gateway running LagLens, but Qualcomm/Broadcom Wi-Fi | Locate + line fix + verify; Wi-Fi via priority tags (DSCP→WMM, RFC 8325) and band/AP steering (802.11v) |
| **Add-on box** | Locked ISP router | A small LagLens box (PC / mini-PC / Raspberry Pi) between the ISP router and the home: shapes the line, locates, verifies; can also be the home's Wi-Fi |
| **Diagnose only** | No control at all | Measure, locate, explain, advise ("move the TV to 5 GHz"; "the laptop's upload is the cause") |

**Real deployment (who runs it):** the **ISP** pushes LagLens to its own gateways as a software update or container app. That means RDK-B or prplOS, managed over **TR-069 / TR-369 (USP)** with a TR-181 vendor extension, packaged as a prpl LCM container. The customer buys nothing. OpenWrt and our PC are the open, testable stand-ins for that gateway.

## 5. Prototype for Round 2 (what we actually build)

### 5.1 Hardware

| Role | Device | Notes |
|---|---|---|
| **LagLens gateway** (Add-on box) | **PROPOSED (12 Dec 2026, USB passthrough UNVERIFIED):** MacBook M5 running the UTM **Ubuntu 24.04 VM**, with USB-LAN adapters (3 x USB-C, 1 x USB-A, hub) passed to the VM: CAKE, IFB, nftables, collector, controller, dashboard. The desktop PC (i7-8700) is not available | Uma |
| WAN-1 | **Kesav's Airtel router**, 40 Mbps plan (upload not yet measured), 4 LAN ports, into USB-LAN #1 | Kesav |
| WAN-2 (optional, variable-speed case) | Samsung Galaxy M35, Airtel SIM, **USB tethering** (mobile data). The neighbour's Jio Wi-Fi is for the Mac's management only, not a test WAN | Uma |
| Home Wi-Fi, Full level | Not available (no AP, no ESP32). Wi-Fi airtime control (S4) is **NOT TESTED**; clients are wired | - |
| Management / extra ports | Dell P322QE 4K USB-C hub monitor (RJ45 + USB-A), USB hub | Uma |
| Clients | MacBook M5 (video call), Galaxy Book5 360 (game), Vivobook 16X (download), both Windows, wired (Ethernet ports UNVERIFIED). The Mac is the gateway host, so it is not a client | Kesav |
| ML training | Mac (Kiro) or the PC; LightGBM is CPU-light | Uma |
| Lab (EMULATED) | Network namespaces in the UTM Ubuntu VM on the Mac (never at the same time as the real gateway): `lab/testbed.sh` | Uma |
| Builder | MacBook M5 with **Kiro**; Kesav runs the client devices on test day only | Uma |

```
 Airtel router ──USB-LAN #1 (WAN)──┐
                                   ├──► Mac: UTM Ubuntu VM = LagLens gateway ──USB-LAN #2 (LAN)──► wired Galaxy Book · Vivobook   (PROPOSED, UNVERIFIED)
 Galaxy M35 (SIM, optional) ──USB──┘    collector · classifier · locator · estimator · policy · enforcer · verify · dashboard · Lag Report
```

### 5.2 Software modules (`laglens/`, Python + Linux tools; all built by Uma with Kiro; layout in `docs/02` §1)

| Module | Job | Spec |
|---|---|---|
| `probe` | Capability check: CAKE? IFB? airtime weight? AQL? second WAN? → sets the level | 04 |
| `collector` | Split RTT per device, tc/iw stats, conntrack flows → Sample | 02 |
| `classifier` | Flow features → LightGBM + calibrated abstain; rules baseline | 03 + 07 |
| `estimator` | Line speed tracking (delay-based + change-point); cake-autorate baseline (pinned commit) | 03 |
| `locator` | Bottleneck verdict + confidence; threshold-rules baseline | 03 |
| `policy` | Intent + guardrails → actions | 04 |
| `enforcer` | CAKE/IFB/nft (line), `iw` airtime/AQL (Wi-Fi), `ip rule` (path) | 04 |
| `verify` | Health check, rollback, watchdog → static CAKE | 04 |
| `api` + dashboard | Live per-device delay, lanes, decision timeline, Lag Report, "Boost my call" button | 05 |

### 5.3 Test scenarios

| # | Scenario | Shows |
|---|---|---|
| S1 | Big download + video call | Bufferbloat fixed on the line |
| S2 | Line drops 100 → 20 Mbps (lab), and live mobile-data dips (real SIM) | Estimator follows the line |
| S3 | Someone uploading at home | Locator finds the uploader, upload lane shaped |
| S4 | **NOT TESTED** (no ESP32, no Wi-Fi AP). Slow Wi-Fi device hogs airtime (ESP32 in 11b) | Locator says "Wi-Fi, device X"; airtime weight fixes it (Full level) or advice (Partial) |
| S5 | WAN-1 dips while WAN-2 is fine | Bulk download moved to the second connection |

**Arms compared:** no QoS · static CAKE + port rules · cake-autorate · **LagLens**. Each runs 5+ times with fixed seeds; the noise floor is measured (A/A runs).

### 5.4 Targets (to be measured; never claimed before measuring)

- Call/game **added delay < 30 ms** (p95) during a big download.
- **≥ 90 %** of download speed kept; **zero starvation** of any lane.
- **< 5 s** to settle after the line drops 100 → 20 Mbps.
- Responsiveness (RPM) "poor → good".
- Classifier macro-F1 and abstain rate; locator F1 on injected faults.

Results are labelled **EMULATED** (lab, simulated) or **REAL HOME** (real client traffic through the gateway VM, Airtel line/SIM). Real-home shaping or routing is claimed only after the VM network gate passes (`docs/01` §1). We also report a section on results that don't favour us.

## 6. Brief constraints, and how we meet them

| Constraint | How |
|---|---|
| No payload inspection | Headers, sizes and timing only; DPI tools used only offline to label training data |
| Linux tc / CAKE / mac80211 | Core of the enforcer |
| IPv4 and IPv6 | nftables `inet` family, CAKE is protocol-agnostic |
| No starvation | CAKE tin minimum shares; guardrails cap boosts |
| Bounded, observable, reversible | Time-limited actions, decision log, rollback + watchdog |
| Confidence and user correction | Calibrated confidence, abstain, corrections apply live |
| AI must beat a deterministic baseline | Each AI part has a named baseline and metric (§3) |
| Reproducible | Scripted scenarios, seeds, pinned versions, emulation labelled |

## 7. What's new compared with existing open tools

1. **Locate before acting:** existing open QoS (CAKE + cake-autorate) manages the line only and can't see Wi-Fi.
2. **Cross-layer actions** (line + Wi-Fi airtime + path) from one decision.
3. **Verify-or-rollback** based on the activity's own experience.
4. **Plain-English Lag Report** for every decision.
5. **Works on every gateway** through capability levels, with an operator path (RDK-B / prplOS / USP). It also complements experience-measurement tools such as Tata Elxsi's Smart Executor: they measure the experience, LagLens fixes it on the gateway.

## 8. Limitations we state

- Wi-Fi control is downlink only (the AP schedules what it sends).
- Airtime controls depend on the Wi-Fi driver.
- Problems inside the ISP's network aren't bufferbloat, and LagLens can only report them.
- Emulation has fidelity limits.
- No scale or certification testing.
- Production needs vendor Wi-Fi HAL integration and an operator rollout.

## References

[1] *Measuring the Prevalence of WiFi Bottlenecks in Home Access Networks*, arXiv:2311.05499.
[2] Guo et al., *BLADE: Adaptive Wi-Fi Contention Control for Next-Generation Real-Time Communication*, USENIX NSDI 2026 (arXiv:2603.16119).
Other sources: `research/10_round2_updates_and_plan.md` §Sources.
