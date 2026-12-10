# CS3 deep dive: every component, inside the hardware, and how LagLens solves the problem

*29 Oct 2026. Merges four community-research tracks (router/WAN, Wi-Fi/clients, sensing/classification/estimation/verification, control plane/UX/testing) with targeted hardware checks.*

**Source tags**
- **[V]**: read directly (kernel/hostapd/OpenWrt/usteer source, man pages, READMEs, GitHub issues).
- **[S]**: search-result summary only. Reddit, forum.openwrt.org, dev.to, Hacker News and LWN were blocked for direct reading in this session.
- **[K]**: background engineering knowledge.
- **(anecdotal)**: a single user's report.

No number below is invented. Where a source is weak, it says so.

**Companions**
- `02_cs3_innovation_playbook.md`: the LagLens concept
- `04_cs3_open_source_landscape.md`: tools and licences
- `05_cs3_multipath_extension.md`: second internet path
- `06_cs3_band_ssid_strategy.md`: Wi-Fi bands and SSIDs (corrected)
- `07_cs3_solution_components.md`: component list and glossary

---

## Part A: inside the box, following one packet

```
DOWNLOAD (ISP → you)                                                          UPLOAD is the reverse
Internet ─► ISP core/BNG ─► OLT ══fibre (GPON: 2.488 Gb/s down shared, 1.244 Gb/s up)══► ONT/ISP box
  ─► Ethernet cable ─► Router WAN port: PHY → MAC/switch → DMA RX ring → CPU (NAPI poll, GRO)
  ─► netfilter: conntrack · NAT · nftables marks ─► routing / policy routing (which LAN/WAN)
  ─► IFB + CAKE "ingress" shaper (our download control point)
  ─► LAN: switch port ─► wired device
     or Wi-Fi: mac80211 per-station FQ-CoDel queues → airtime scheduler (weights) → AQL limit
            → driver/firmware → A-MPDU aggregation → radio/PHY (MCS, MIMO) → antennas ─► client NIC
  ─► client OS TCP/UDP stack ─► app (jitter buffer, video player)

Queues that can bloat:  ISP/OLT/ONT buffers · router driver rings (BQL tames) · offload engines (bypass qdisc!)
                        · Wi-Fi driver/firmware (AQL tames) · client socket buffers · app buffers
```

### A1. Fibre, ONT and the ISP box (the signal entry point)

**What is inside**
- An optical transceiver turns light into electrical signals, with one fibre carrying both directions on different wavelengths [K].
- A **PON MAC** speaks GPON framing. The ISP configures it remotely over OMCI and registers it by serial number [S].
- An Ethernet side, usually with a router, Wi-Fi and VoIP in the same ISP box.
- GPON runs at **2.488 Gb/s downstream and 1.244 Gb/s upstream, shared** among the homes on one splitter [S].
  - The common *Class B+* optics give an OLT receiver sensitivity of about −28 dBm and overload of −8 dBm, about 28–29.5 dB of link budget. ONU-side figures vary by vendor (about −27 to −27.5 dBm) [S] ([datasheet](https://resource.naddod.com/files/%20products-Optical%20Transceivers%20%26%20Cables/2023-09-26/sfp-gp43-b-datasheet-008215.pdf), [ITU G.984.2](https://itu.int/dms_pubrec/itu-t/rec/g/T-REC-G.984.2-201908-I!!TOC-HTM-E.htm)).

**Why it matters for CS3**
- The ISP box and the ISP's own queues are often where **bufferbloat** sits. We must shape *below* that bottleneck so the queue forms in our router, where CAKE controls it.

**What people experience in India [S, mostly anecdotal]**

| ISP | What users report |
|---|---|
| JioFiber | Bridge mode is inconsistent (VLAN 1015 recipes; "VLAN already configured" errors; connection drops). Disabling TR-069 reportedly breaks JioCall and the set-top box. IPv4 is CGNAT, and IPv6 reports conflict (/64-only vs prefix delegation). ([OpenWrt forum](https://forum.openwrt.org/t/how-to-connect-to-jio-fiber-ont-router-in-bridge-mode/99331), [GitHub discussion](https://github.com/fawazahmed0/Jio-fiber-Modem/discussions/2) [V]) |
| Airtel Xstream | Mostly CGNAT. One user's bridge mode was disabled, and Airtel asked for a ₹299+GST static IP to restore it; others still have bridge mode. Double NAT is the common workaround ([TechEnclave](https://techenclave.com/t/airtel-disabled-my-working-bridge-mode-now-wants-352-month-to-enable-it/431427)). |
| BSNL FTTH | ONT in bridge mode plus PPPoE on OpenWrt works. The VLAN ID varies, and PPPoE has no hardware acceleration, so it is CPU-heavy ([TechEnclave](https://techenclave.com/t/running-bsnl-ftth-in-bridge-mode-paired-with-mikrotik-router-os/414168)). |

- **Replacing the ONT with an SFP GPON stick** is popular in Europe. It means cloning the serial, vendor ID and OMCI values, and it may breach ISP terms. **Not recommended here** [S] ([guide](https://kaspars.net/10962), [dev.to](https://dev.to/alpha018/how-to-connect-your-router-directly-to-fiber-without-your-isps-modem-sfp-gpon-hack-15b2)).
- **Much Indian "lag" is ISP routing** (for example, paths to game servers dying mid-route). SQM cannot fix that; it fixes *latency under load*, not base RTT [S].

**Optimise for LagLens**
- Design for **double NAT behind an ISP box you cannot reliably bridge**:
  - Our router is the only device on the ISP box's LAN.
  - Turn the ISP box's Wi-Fi off, otherwise its clients bypass our shaper.
  - Shape below the true bottleneck.
- Check the ONT's **optical receive power** in its web page. A value near the receiver's limits explains drops that no QoS can fix (O9).
- With PPPoE, shape on `pppoe-wan` and add **+8 bytes** of overhead [S].
- Report **latency increase under load**, not raw ping, so ISP routing isn't blamed on the shaper.

### A2. WAN port: PHY, MAC and switch

**What is inside**
- The PHY handles copper signalling.
- The MAC handles Ethernet frames.
- The switch ASIC handles ports and VLANs (Linux DSA exposes each port as an interface).
- Link negotiation covers 1G/2.5G and Energy-Efficient Ethernet (EEE) [K].

**Community findings [S]**
- A Pi 4 with a TP-Link UE300 USB NIC reached about 900+ Mbps with SQM only after **turning EEE off** and enabling packet steering. Other users reported 644/648 Mbps with SQM.
- netem rate limiting misbehaves, so use tbf or CAKE for rate and netem only for delay ([OpenWrt forum](https://forum.openwrt.org/t/a-few-sqm-benchmarks/71479), [netem list](https://lists.linuxfoundation.org/pipermail/netem/2017-February/001672.html)).

**Optimise**
- Check the link speed with `ethtool`.
- Disable EEE on USB NICs.
- Set MTU 1492 / MSS clamping on PPPoE.
- Put VLAN tags in the switch, not in software, where possible. If you tag in software, CAKE needs the `ether-vlan` overhead.

### A3. The SoC: CPU cores, RAM, flash and offload engines

**CPU.** CAKE shapes on **one core**, so single-core speed sets the maximum shaped rate [V/S]. Community numbers (anecdotal, configuration-dependent) [S]:

| Device / SoC | Reported CAKE shaping |
|---|---|
| MT7621 (ER-X, older routers) | about 120–150 Mbps |
| **MT7981, dual Cortex-A53 @1.3 GHz, 256 MB (Xiaomi AX3000T, OpenWrt One)** | Conflicting: about 200 vs about 450 Mbps; "fine for 250/50". **Measure your own.** |
| RK3399 (NanoPi R4S) | about line-rate gigabit on the big A72 cores; about 540 Mbps on a little core |
| RK3588S (NanoPi R6S) | about 800 Mbps, then about 1400 Mbps with a CPU-affinity script; one user saw 76 Mbps. Wide spread. |
| Raspberry Pi 4 + USB3 NIC | about 644–900+ Mbps after tuning |
| Intel N100 mini-PC | 1 Gbps OK (about 75% of a core); not 2.5 Gbps |
| GL-MT6000 (MT7986) | CAKE about 850–880 Mbps at A+ (fq_codel about 900+) |

([MT7981 thread](https://forum.openwrt.org/t/mt7981-sqm-performance-200-mbps-vs-mt7622-500-mbps/188426), [R4S](https://forum.openwrt.org/t/nanopi-r4s-and-gigabit-sqm/140534), [R6S](https://forum.openwrt.org/t/sqm-optimization-for-nanopi-r6s-with-24-10-4/243769), [N100](https://forum.openwrt.org/t/can-intel-n100-mini-pc-reach-gigabit-sqm-or-even-2-5g-sqm/242772))

- **Multi-core CAKE (`cake_mq`) on OpenWrt 25.12 is broken in practice.** Open issue [#22344](https://github.com/openwrt/openwrt/issues/22344) [V] reports:
  - about 40/20 Mbps with `use_mq` vs about 355/647 Mbps single-queue on IPQ807x;
  - MediaTek drivers use only one TX queue, so there is no benefit there.

  → **Use plain single-queue CAKE.**
- **Interrupts and packet steering (RPS/XPS):** the OpenWrt `packet_steering` option spreads receive and transmit work across cores. Results are mixed: it helps some multi-core boxes, and one GL-MT6000 user saw better latency with it off [S] ([forum](https://forum.openwrt.org/t/packet-steering/199045)). → **Run an A/B test.**
- **CPU headroom matters:** cake-autorate defaults drove an Archer C7 to **100% CPU at idle**, falling to about 30–40% with a 1 s ping interval. Its maintainer says CAKE alone saturates that box below 100 Mbps [V] ([issue #228](https://github.com/lynxthecat/cake-autorate/issues/228)).

**Offload engines** (MediaTek PPE, WED; Qualcomm NSS) push packets past the CPU, and **past the qdisc**:
- **Hardware flow offload bypasses SQM entirely.** Turn it off on the shaped interface [S] ([OpenWrt SQM doc](https://openwrt.org/docs/guide-user/network/traffic-shaping/sqm)).
- Software offload results are disputed, so test both on and off.
- **WED (Wi-Fi offload) bypasses AQL/airtime fairness**, so turn it off for latency work [S] ([OpenWrt WED](https://openwrt.org/docs/guide-user/network/wifi/wed)).
- On the AX3000T AN8855 revision, hardware offload reportedly doesn't work at all. One user measured 1–2% CPU with hardware offload vs 70–75% without [S].
- WED on MT7981 with 256 MB RAM reportedly eats noticeable memory on 25.12 [S].

**RAM.** Holds the conntrack table, CAKE buffers (`memlimit`) and our daemons. 256 MB is tight once Python, an ML model and exporters run, so keep heavy analytics on the laptop [K].

**Flash.** Writes wear it out. Keep logs and time series in RAM (`/tmp`) and ship them off-box; persist only the small last-known-good state [S] ([OpenWrt statistics](https://openwrt.org/docs/guide-user/luci/luci_app_statistics)).

**Optimise / show judges:** `mpstat -P ALL 1` during flent RRUL, to report: "CAKE + classifier + estimator cost X% of one core at Y Mbps" (E5).

### A4. The kernel packet path (where our control points are)

| Stage | Technology | Our control or measurement point |
|---|---|---|
| RX/TX rings + DMA | NIC driver, NAPI | `ethtool -S`, `/proc/interrupts`. **BQL** (Byte Queue Limits) caps bytes in the driver TX ring so the qdisc, not the ring, holds the queue [S] ([Linux Journal](https://www.linuxjournal.com/content/queueing-linux-network-stack)) |
| GRO/GSO/TSO | Merges or splits packets into "super-packets" | Super-packets cause micro-bursts. **CAKE splits GSO by default (`split-gso`)**: the patch halved inter-packet latency with no throughput loss in a 4-stream test [S] ([commit](https://upd.dev/kernel/linux/commit/2db6dc2662ba)) |
| netfilter | conntrack, NAT, **nftables** | Our classifier's marks: DSCP for CAKE tins, fwmark for path. **Wash ISP DSCP, then restore our own on ingress via `tc ctinfo`** (the QoSmate / cake-qos-simple pattern) [V] |
| Routing | FIB + `ip rule` (policy routing) | Which WAN a flow uses (multi-WAN extension) |
| Egress qdisc | **CAKE** (or fq_codel/HTB/HFSC) | Upload shaping, tins, per-host fairness |
| Ingress via IFB | **CAKE `ingress`** on `ifb4wan` | Download shaping, which is most home traffic |
| Wi-Fi TX | mac80211 TXQs | See A5 |

**Exact CAKE settings** (from the man page [V], sqm-scripts defaults [V] and community practice [S]):

```
# upload (egress on WAN)
tc qdisc replace dev wan root cake bandwidth <0.90–0.95 × measured up> diffserv4 dual-srchost nat \
   overhead 44 mpu 84            # fibre guess; +8 on pppoe-wan; 'docsis' for cable
   [ack-filter only if down:up ≥ ~10:1]
# download (ingress via IFB)
tc qdisc replace dev ifb4wan root cake bandwidth <0.85–0.90 × measured down> diffserv4 dual-dsthost nat \
   ingress overhead 44 mpu 84
```

**Why these settings**
- `diffserv4` tins have built-in thresholds: Voice 25%, Video 50%, Best Effort 100%, Bulk 6.25%. That is the **kernel-enforced no-starvation guarantee** (K4).
- `dual-*host nat` gives each device a fair share even behind NAT: the three TVs plus the console (E3).
- sqm-scripts **washes and ignores ingress DSCP by default**, and sets overhead to 0, so you must set overhead yourself [V] ([defaults.sh](https://raw.githubusercontent.com/tohojo/sqm-scripts/main/src/defaults.sh)).

### A5. The Wi-Fi chain: queues, scheduler, firmware, radio, antenna

**What is inside**
- mac80211 keeps **per-station, per-TID FQ-CoDel queues** (CoDel target 20 ms, interval 100 ms, ECN on) [V].
- A **DRR airtime scheduler** shares airtime by station **weight** (default 256) [V].
- **AQL** caps the airtime queued in driver/firmware: 5 ms low / 12 ms high per TXQ, 50 ms for multicast [V].
- The firmware then aggregates frames (A-MPDU) and transmits at an **MCS** chosen by rate control, over MIMO/OFDMA radios and antennas [K].
- The kernel maps **DSCP → Wi-Fi priority per RFC 8325**:

  | DSCP | Wi-Fi user priority (access category) |
  |---|---|
  | EF | UP6 (Voice) |
  | AF4x | UP4/5 (Video) |
  | CS1 | Background |

  So **marks we set on the router automatically pick the Wi-Fi queue** [V].

**Driver capability decides what we can enforce [V]:**

| Driver | Airtime weights / AQL |
|---|---|
| mt76 (MediaTek) | Yes, both |
| ath9k | Airtime fairness yes |
| ath10k | AQL yes; airtime fairness conditional on firmware |
| **ath11k/ath12k (Qualcomm Wi-Fi 6/7)** | **Neither**: `iw … airtime_weight` returns `EOPNOTSUPP`. A patch series adding them is under review, not merged [S]. |
| Broadcom | Not mac80211 at all |

**Community [S, mostly anecdotal]**
- WED bypasses AQL.
- AQL limits of about **1500–2500 µs** gave lower latency at some bulk-throughput cost on a GL-MT6000.
- The WMM Voice queue doesn't aggregate, so use Video (AF41/CS4) for anything above voice bitrate.
- Airtime fairness on stock ASUS/Broadcom firmware breaks Sonos/WiiM discovery.
- Wi-Fi 7 MLO causes disconnects on several vendors.
- Wi-Fi was the bottleneck "100% of the time" for access links over 800 Mbps in a 47-home study (throughput, not latency) ([arXiv 2311.05499](https://arxiv.org/abs/2311.05499)).

**Optimise**
- **mt76 hardware, with WED off.**
- **hostapd `airtime_mode=0`; LagLens alone sets per-station weights** (modes 2/3 overwrite them every 200 ms [V]).
  - Weights limited to {128, 256, 512, 1024}, never 1, with a TTL back to 256.
- **Per-station AQL** (debugfs `stations/<MAC>/aql`) lowered only for the latency-critical device.
- Capability detection (`iw phy`), with a fallback to DSCP/tc-only.
- RF hygiene:
  - 2.4 GHz: 20 MHz on channels 1/6/11, `cell_density 2`.
  - 5 GHz: 80 MHz on non-DFS channels 36–48 for demos.
  - At most 3 SSIDs per radio; MLO and 802.11r off.

  Details are in `06_cs3_band_ssid_strategy.md`.

### A6. Inside the client devices

**What is inside:** a Wi-Fi NIC whose driver decides roaming, an OS TCP stack (CUBIC/BBR, TCP timestamps, ECN), and apps with jitter buffers or adaptive bitrate.

**Community [S]**
- **Apps rarely mark DSCP at home:**
  - Teams marks only via Windows Group Policy.
  - Zoom marks only via an admin setting.
  - Chrome/Meet sends DF unless configured.
  - Consoles are inconsistent: an Xbox marked party chat EF; PS4 users can't set marks.

  → **Classify by flow behaviour, not by DSCP.**
- **802.11v steering is advisory.** Apple, Intel and Windows often ignore polite requests.
- **IoT plugs fail on WPA3/transition/PMF**, so use a WPA2-only IoT SSID.
- **Rotating private MACs** (iOS/Android) silently break per-MAC policies, so re-bind on every association.
- Many smart TVs have **100 Mbps Ethernet**. 4K streaming needs about 15–25 Mbps.
- Cloud gaming (NVIDIA GFN) wants under 40–80 ms RTT and 25 Mbps at 1080p60 ([NVIDIA](https://www.nvidia.com/en-in/geforce-now/system-reqs/)).
- **Windows TCP timestamps:** I found no confirmation either way. Measure coverage (pping counts `TCP_TS` vs `TCP_noTS` [V]).

---

## Part B: our software modules, with tech, source, what people report, and the best choice

Each module is independently testable (C6). Source links are in the cited docs and below.

### S1 Collector (Sense)

**Tech**
- **ePPing (passive TCP RTT)** on WAN and br-lan, giving the **internal leg** (router↔client) and the **external leg** (router↔server).
- **irtt**: UDP one-way delay, jitter (IPDV) and loss per direction.
- **ICMP reflectors.**
- Per-tin CAKE stats from `tc -j -s qdisc`.
- Interface counters, `iw station dump` (retries, `tx_duration`, `expected_throughput`, signal), and CPU per core.

**People report**
- Passive RTT is **blind to UDP** (games, WebRTC, QUIC) [V].
- ICMP is often deprioritised by vendors (irtt FAQ [V]).
- ath10k retry counters can read 0 on some firmware [S].
- ePPing does more than 1 Mpps on one core, but struggles above about 100k reported RTTs/s, so aggregate [S].

**Best choice**
- Passive RTT for TCP, plus irtt to a **self-hosted** server for UDP/OWD.
- Ping at about 20 Hz total only while loaded; sleep when idle. This mirrors cake-autorate: 6 pingers at 0.3 s, sleeping after 60 s below 2 Mbps [V].
- Read counters every 200 ms.
- **Report coverage** (% of traffic with passive RTT).

**Clauses:** K1 C2 C4 E2 E5.

### S2 Flow classifier (Understand)

**Tech:** nfstream features (sizes, inter-arrival times and directions of the first 8–10 packets, plus 1 s windows of pps, size variance, up/down ratio, periodicity, concurrent-flows-per-host) → **LightGBM** → calibrated confidence → **abstain**.

**People report**
- Heuristics such as qosify's packet-size/pps rules give false positives; nobody has measured qosify's misclassification rate [S].
- **Apps don't mark DSCP; ISPs remark or drop it.** QoSmate washes both directions by default, and dscpclassify ignores client CS6/CS7 [V].
- **Rules silently fail.** In QoSmate issue #111 a CS5 rule missed QUIC on port 443 and flow offload was on [V] ([issue](https://github.com/hudra0/qosmate/issues/111)). → **Verify marks with tcpdump.**
- **ML accuracy in papers is often leakage**: per-packet splits, IP/port shortcuts ("Sweet Danger of Sugar" 2025; ShortcutCatcher [V](https://github.com/SmartData-Polito/ShortcutCatcher); Arp et al. "Dos and Don'ts" [S]).
- Waiting for packets dominates classification latency, not inference (ServeFlow [S]).

**Best choice: a decision cascade**
1. User correction.
2. Deterministic rules: Teams/Zoom ports, console IP plus UDP not on 443.
3. LightGBM on header/timing features only (no IPs, ports or ASN).
4. Abstain → Best Effort.

Supporting practices:
- **Classes:** game, conversational A/V, streaming, bulk, interactive, background.
- **Calibration:** isotonic. Set a per-class precision target, because wrongly promoting bulk costs more than a missed promotion.
- **Re-classify every window**, so a flow can be demoted.
- **Split train/test by session and day**, and hold out an app entirely.
- **nDPI, SNI and JA4 only as offline labellers**, never as runtime features. nDPI reads cleartext handshake bytes, and judges may call that payload inspection (K1).
- **Baseline (C7):** qosify/QoSmate/dscpclassify thresholds.
- **Show:** per-class F1, confusion matrix, abstain rate, accuracy vs packets seen.

**Clauses:** C1 C7 K1 K5 E1 E5.

### S3 Correction store (feedback)

**Tech:** user overrides (key: device + protocol + coarse signature; scope; TTL) sitting above the classifier, also stored as labelled samples.

**People report**
- Firewalla has "report incorrect category" [S].
- Palo Alto application-override applies **only to new sessions** [S].
- Users want a visible "Unknown" bucket [S].
- QoSmate caps the game class at 15% of upload + 400 kbps and warns against prioritising everything [V].

**Best choice**
- **Apply corrections to live flows too**, by rewriting the conntrack mark. Target: correction-to-effect under 1 s.
- Retrain on a schedule with correction samples weighted up, checked against a fixed held-out set.
- Cap the total priority share; whitelist client classes (no CS6/CS7).

**Clauses:** K5 C5 C7 E1.

### S4 Link-capacity estimator

**Tech:** a delay-based control loop per WAN that adjusts CAKE `bandwidth`.

Existing controllers and their defaults:

| Tool | Default behaviour |
|---|---|
| **cake-autorate** [V] | 3-of-6 detection; 30 ms delta threshold; cuts ×0.99–0.75; raises ×1.00–1.04 above 75% load; refractory 300 ms / 1 s; reflector rotation on +20 ms baseline / +10 ms delta EWMA; minimum rate if no reflectors for 10 s |
| **sqm-autorate** [V] | 15 ms threshold; settles in 30–90 min on variable links |
| **QoSmate autorate** [V] | +2% below a 5 ms delta, −15% above 10 ms, every 500 ms |
| **Gargoyle ACC** [V] | A tighter ping limit whenever a realtime class is active: **prior art for intent-aware rate control** |
| **LibreQoS StormGuard** [V] | `dry_run`, CSV decision log, passive + active RTT + TCP retransmits |

**People report**
- Reflectors: use anycast DNS; never ISP hops (ICMP rate-limited) or game servers (don't reply) [V] ([issue #266](https://github.com/lynxthecat/cake-autorate/issues/266)).
- CAKE's built-in `autorate-ingress` is too unstable on LTE [S].
- One-way delay stopped "panicking" on upload-only congestion (anecdotal) [S].
- Starlink-specific code was removed upstream for lack of evidence [V].

**Best choice**
- Prefer one-way delay to your own irtt server; fall back to 4–6 anycast reflectors.
- cake-autorate-style detection, **plus a change-point detector** (CUSUM / Page-Hinkley / BOCPD) on the delay delta and the achieved rate.
  - On a step change, cut **straight to about 0.9 × the achieved rate** (handles 100→20 Mbps fast).
  - Then probe up at most 2–4% per step.
- **Intent-aware threshold:** about 5–10 ms when a call or game is active, 15–30 ms otherwise (Gargoyle precedent).
- Write it as a single process, not dozens of shell processes, and report CPU.

**Show judges:**
- time-to-detect;
- time-to-settle;
- peak added latency;
- oscillation count;
- utilisation;
- |estimated − true capacity|.

Compare against a static shaper at 85–90% and against unmodified cake-autorate.

**Clauses:** C2 C5 C7 E1 E2 E4 E5.

### S5 Bottleneck locator (LagLens core)

**Tech:** combines the internal and external RTT legs, Wi-Fi station health, WAN CAKE backlog and per-host upstream share.

**People report**
- crusader: "Wi-fi drivers injecting hundreds of milliseconds of latency" [V].
- A dev.to post found "even the router was lagging": test *where* it slows, not just *whether* (anecdotal) [S].
- LibreQoS uses per-circuit TCP RTT and retransmits to separate shaping, upstream and RF problems [S].
- Prior art: an IETF draft notes Wi-Fi trouble shows as high first-hop delay with low loss. BISmark found in-home latency significant [S].

**Best choice: an explainable scored rule set as the baseline, and a gradient-boosted attribution model as the "AI" (C7)**

| Verdict | Evidence |
|---|---|
| **WAN** | achieved rate ≥ 0.8 × shaper **and** external-leg RTT rising **and** WAN CAKE backlog/drops rising |
| **Wi-Fi (station X)** | internal-leg RTT for X rising while WAN utilisation is low, **plus** retry rate up or MCS/signal down |
| **In-home uploader** | upstream ≥ 0.8 **and** one host > 50% of transmitted bytes **and** upload OWD rising |

- Validate with **injected faults** (netem/tbf on WAN, distance or attenuation on Wi-Fi, an iperf upload from one host).
- Report the confusion matrix and time-to-diagnose.

**Clauses:** C4 C5 C7 E1 E2 K1.

### S6 Policy engine (Decide)

**Tech:** a pure function from (intents + telemetry snapshot) to desired state (tin map, marks, shaper rates, airtime weights), wrapped in a **level-triggered, idempotent reconcile loop** running about every 1 s.

**People report**
- Strict-priority setups let gaming "crowd out everything else" [S].
- CAKE alone can't prioritise one device; you need a classifier and marks [S].
- OPA's memory footprint is a concern on routers [S].
- Kubernetes lesson: an edge-triggered controller loses the event forever if it misses it, so be level-triggered [S].

**Best choice**
- Intent schema with **mandatory TTL**; max **2 concurrent boosts** (Google allows 1 [S]).
- Boosted traffic goes into the Voice/Video tins, whose 25%/50% thresholds are the **kernel's anti-starvation floor**.
- Guardrails live in a small Python/CUE validator on the router; OPA only on the edge tier.
- **Show:**
  - a policy diff (intent → compiled tc delta);
  - a rejected third boost;
  - TTL expiry returning to baseline.

**Clauses:** C5 C6 K4 K10 O5.

### S7 Enforcers (Act)

**WAN**
- CAKE settings as in A4.
- `tc ctinfo` restores our DSCP on ingress.
- nftables sets with `timeout` implement intents.

**Wi-Fi**
- Per-station `airtime_weight` and AQL (driver-gated).
- 802.11v `bss_transition_request` via hostapd ubus [V], sent only to a client with an active latency-sensitive flow **and** bad Wi-Fi-side RTT or retries.
  - Rate-limited, honouring `steer_reject_timeout`.
  - usteer runs at `aggressiveness` 1–2, raised per client (`aggressiveness_mac_list` [V]) only for clients known to accept steering.

**Multi-WAN**
- nftables marks + `ip rule`, **per flow, conntrack-sticky**.
- **mwan3 is still iptables-based**: 2.12.x depends on iptables/ipset [V]. Prefer **pbr** (nftables-native [V]) or your own nft marks on 25.12.
- One CAKE + estimator per WAN.
- Steer only the interactive class to the backup path when the primary degrades; bulk stays put.
- No bonding in the demo: relay VPS latency and complexity [S] (`05_cs3_multipath_extension.md`).

**Clauses:** C3 C5 K2 K3 K4.

### S8 Safety / transaction manager

**Tech:** PLAN → DRY-RUN (shadow) → APPLY → CONFIRM window → COMMIT or ROLLBACK, plus last-known-good (LKG) and a watchdog.

Prior art:
- OpenWrt rpcd `uci apply {rollback, timeout}` (default 60 s; LuCI uses about 90 s, older configs 30 s) [V/S].
- netplan try (120 s), Juniper commit confirmed (10 min).
- StormGuard dry-run.

**People report**
- Commit-confirmed "saved my bacon" [S].
- LuCI rollback **misfires when the change disconnects the person confirming** (for example a Wi-Fi password change made over Wi-Fi) [S].
- rpcd snapshots live in tmpfs, so **rollback likely isn't reboot-safe** (our reading of the code [V]).
- procd respawn loops on a failing service [S].

**Best choice**
- **Runtime-only changes, never persisted until committed**, so a crash or reboot comes back to the static-CAKE baseline.
- **Confirm on a health predicate, not a human**: p95 RTT under load ≤ baseline + X, no host at 0 throughput, controller heartbeat alive.
- LKG stored with a hash.
- A separate watchdog flushes our marks and restores the baseline if the heartbeat goes stale.
- cake-autorate-style min/max bounds, refractory periods and a cap on actions per minute.

**Demo:**
- push a bad policy (shaper at 1 Mbps) and show auto-rollback;
- kill the controller and show the watchdog restoring the baseline;
- reboot and show the baseline comes back.

**Clauses:** K4 K10 O8 O9.

### S9 QoE verifier (Prove)

**Tech**
- flent (rrul, rrul_be, rtt_fair, voip via irtt).
- crusader.
- goresponsiveness (RPM).
- irtt "call" probe: 20 ms, 160–200 B.
- **Real WebRTC `getStats`.**
- **vcaml**: estimates call frame rate, bitrate and resolution **from IP/UDP headers only**; frame rate within 1.5 frames on average [V/S] ([vcaml](https://github.com/noise-lab/vcaml)).

**People report**
- Waveform grade thresholds are **not officially documented**; third-party tables disagree [S].
- **"A+ but still lagging"** is common: router CPU, other household traffic, ISP jitter [S].
- OpenWrt's 2025 guide calls flent "the GOAT" and proposes a **"virtual household"** test [S].
- RPM reacts strongly to router settings (one user went from 89–144 to 1315–1687 RPM, anecdotal) [S].

**Best choice**
- One automated harness: 3 scenarios × {no QoS, deterministic baseline, LagLens}.
- Per class: p50/p95/p99 added latency, IPDV jitter, loss, Jain's index, goodput, RPM, CPU.
- Ground truth from WebRTC stats plus vcaml-style header-only QoE (stays within K1).
- Waveform/Cloudflare only as a familiar sanity check, showing raw ms values.

**Clauses:** C4 C7 E2 E3 E4 E5 K1.

### S10 Intent API and UI

**Commercial references**
- **Google Nest Wifi:** prioritise *one* device, about 70% of bandwidth, for 1/2/4/8 h [S].
- **Plume/xFi:** boost a category, person or device for 3 h / 6 h / end of day [S].
- **TP-Link HomeShield:** timed device priority [S].
- **eero:** "optimise for conferencing and gaming", best under 500 Mbps [S].

**People report**
- **Opaque "smart QoS" loses trust.** eero users can't tell what it does, and one saw upload bloat rise more than 50 ms [S].
- **ASUS users regain speed by turning off Adaptive QoS / Trend Micro features** [S].
- TP-Link Deco priority bugs [S].
- Users want **scheduled or persistent** priority (IFTTT hacks for Google Wifi) [S].

**Best choice**
- One-tap boost with mandatory TTL (30 min / 1 h / 4 h), live countdown, "End now", at most 2 concurrent boosts.
- **Transparency as the differentiator:** show what changed, the guardrail in force ("others keep ≥ X%") and a before/after latency sparkline.
- **Activity intents** (call, gaming, big download), not just device intents.
- REST API: `POST/GET/DELETE /intents`, `GET /state`, `POST /rollback` (returns `accepted|rejected(reason)`, `txn_id`).
- Optional Home Assistant via MQTT.
- **Always show throughput and CPU** next to latency, so we can't be accused of the "QoS killed my speed" problem.

**Clauses:** O5 C5 K10 O8.

### S11 Dashboard and telemetry

**Tech:** Prometheus + Grafana; prometheus-node-exporter-lua on OpenWrt; collectd-mod-sqm; cake-stats (a web UI with JSON/SSE, **not** a Prometheus exporter [V]); smokeping_prober.

**People report**
- No maintained CAKE Prometheus exporter exists [S].
- Counters are cumulative, so rates need two samples.
- Plotting ack-drops alongside drops and marks is awkward [S].
- cake-autorate's author: "On CPU saturation, bandwidth on a running CAKE qdisc is throttled", so log CPU [V].

**Best choice**
- Write **our own ~60-line exporter** that parses `tc -j -s qdisc`, nft per-host counters and probe histograms.
- **One screen, four rows:**
  1. Latency under load (p50/p95/p99 + RPM)
  2. Throughput per host and class
  3. Jain's fairness
  4. CAKE internals + CPU per core
- **Grafana annotations** for every controller event (intent, apply, confirm, rollback, TTL expiry, rate change).
- Baseline and LagLens panels share the same axes.

**Clauses:** O3 K10 O4 O8.

### S12 Test harness (emulation)

**Tech:** network namespaces + veth; netem for delay/jitter/loss; **tbf or CAKE for rate**; flent batch mode with `-x` metadata; NeST (a Python netns testbed) [S]; Mininet-WiFi for logic only.

**People report**
- netem's rate is approximate and its jitter reorders packets [S].
- Namespace testbeds **miss Wi-Fi effects** [S].
- Mixing wmediumd Wi-Fi nodes with tc nodes is "difficult or impossible" (anecdotal) [S].
- flent CDFs are the community's accepted evidence [S].

**Best choice**

Topology:
```
ns-wan-server ↔ ns-isp (netem delay + tbf rate + big FIFO = realistic bloat) ↔ ns-router (DUT)
              ↔ ns-lan-bridge ↔ ns-tv1..3, ns-console, ns-laptop, ns-callclient
```

- YAML scenarios with seeds and a timeline.
- `make experiment` runs baseline and LagLens on the same seed, N ≥ 5.
- Saves an immutable artefact directory per run: manifest with git SHA, kernel version, qdisc dump and scenario hash.
- Verifies the configured rate with iperf before every run, and aborts if harness CPU exceeds about 80%.
- **Every plot is labelled "EMULATED"**, and Wi-Fi is tested on the real router.

**Clauses:** K7 K8 O4 O8 O9 C6.

### S13 Data store

**Tech**
- Prometheus TSDB on the laptop.
- An append-only **JSONL decision log**, queried with SQLite/DuckDB: `{ts, txn_id, intent_id, trigger snapshot, policy_version, desired_state_hash, diff, guardrail_checks, action, outcome, health before/after}`.

**People report:** flash wear from frequent writes [S]; cake-autorate's log export/rotate and analysis tooling is a good pattern [V].

**Best choice**
- Keep logs in RAM on the router and ship them off.
- Persist only the last-known-good state.
- One immutable artefact directory per experiment.

**Clauses:** K7 K10 O3 O4.

### H6 Test servers and reflectors

**People report**
- The bufferbloat.net netperf server was taken down because of 24×7 testing [S].
- The public irtt server enforces limits (100 ms minimum interval, 256 B, 60 s) [V].
- cake-autorate spreads pings across about 30 anycast DNS reflectors and sleeps when idle [V].

**Best choice**
- In the testbed, every server runs inside `ns-wan-server` (offline, reproducible).
- On a real WAN, self-host irtt and netserver on a small VPS with HMAC.
- Keep the probe rate low and document the etiquette.

**Clauses:** K7 K8 O9.

### P4 Operator management (what MCV judges know)

**Tech**
- **TR-181** `Device.QoS.*` (Classification, App, Flow, Policer, Queue, QueueStats, Shaper, Scheduler) [V].
- `IPLayerCapacity()` (TR-471) and `Device.BulkData` [V].
- **TR-369/USP** via **OBUSPA**, which has vendor-parameter, operation and event APIs and a USP Services broker over a Unix socket [V]. It is in prplWare and RDK-B [S].
- RDK-B Telemetry 2.0 report profiles [S].

**Gap to state:** TR-181 `DropAlgorithm` lists only RED/DT/WRED/BLUE, and `SchedulerAlgorithm` only WFQ/WRR/SP. There is **no CoDel/fq_codel/CAKE** and **no airtime weight** [V]. Propose a vendor extension:
- `Device.X_<OUI>_LagLens.Intent.{i}` (Subject, Action, TTL, Status)
- `…Txn.{i}` with `Confirm()` / `Rollback()`
- an event `RollbackPerformed!`
- per-tin delay statistics

**Operator value:** the only operator-attributed number found is Telenet + Sandvine claiming an **8% truck-roll reduction** (vendor PR, not USP-specific) [S].

**Stretch demo:** LagLens registers as a USP Service under OBUSPA, and Oktopus or the OBUSPA CLI does Get / Set / Operate.

**Clauses:** O6 O5 K10 O9.

---

## Part C: prototype bill of materials

| Item | Choice | Why |
|---|---|---|
| Emulation router | Linux laptop/VM with namespaces | Reproducible; labelled EMULATED |
| Real router | **One MT7981/MT7986 (mt76) OpenWrt 25.12 router**, e.g. AX3000T at about ₹2–3k [S], or GL-MT6000 for more CPU | Mainline airtime fairness / AQL / weights work on mt76 [V]; WED can be turned off |
| Router OS settings | Single-queue CAKE (no `cake_mq`); flow offload off; WED off; packet steering A/B | Community lessons above |
| Higher-CPU alternative | NanoPi R4S / N100 / Pi 4 + UE300 | If you shape about 1 Gbps |
| Second WAN (optional) | Phone USB tether, with `kmod-usb-net-rndis` | Stability varies by release; test on 25.12 [S] |
| Servers | `ns-wan-server` locally; small VPS for real-WAN irtt/netserver | Probe etiquette |
| Clients | 2 laptops + phone (+ a smart plug for IoT) | Calls, TV-like streams, game-like UDP, IoT |

---

## Part D: how LagLens solves the problem, scenario by scenario

The loop is **Sense → Locate → Decide → Act (bounded, reversible) → Prove**.

**1. ISO download starts during a video call** (brief scenario 1)

| Step | What happens |
|---|---|
| Sense | ePPing external leg and irtt OWD show download delay rising; WAN achieved rate ≈ shaper; IFB CAKE backlog grows |
| Locate | **WAN-down** |
| Classify | The call is flagged as conversational A/V from timing/size, despite no DSCP from the app. The ISO is flagged as bulk (many packets, large size, many flows) |
| Act | nft marks → DSCP AF41/EF for the call, CS1 for the ISO; restored on ingress via `tc ctinfo`. CAKE puts the call in Video/Voice and the ISO in Bulk (still ≥ 6.25%, so no starvation). On Wi-Fi the marks map to the WMM Video queue automatically |
| Prove | Call p95 delay and jitter return near idle; WebRTC freezes ≈ 0; ISO keeps most of its goodput |
| Baseline | Static CAKE without classification relies on per-flow fairness; plain FIFO bloats |

**2. WAN capacity drops from 100 to 20 Mbps** (brief scenario 2)

| Step | What happens |
|---|---|
| Sense | External-leg RTT and OWD jump; achieved rate falls |
| Detect | The change-point detector fires within a few samples |
| Act | Shaper cut **straight to about 0.9 × achieved rate**, then probed up 2–4% per step, inside min/max bounds and refractory periods. The tighter delay target applies because a call is active (the Gargoyle precedent) |
| Prove | Time-to-detect, time-to-settle, peak added latency and oscillation count vs cake-autorate and a static shaper |
| Safety | If reflectors vanish, go to the minimum rate (the known safe state) |

**3. Three TVs streaming plus a gaming console** (brief scenario 3)

| Step | What happens |
|---|---|
| Act | `dual-dsthost nat` gives each device a fair share (Jain's index near 1). The game is classified from about 60 pps of small UDP and goes to the Video tin (AF41/CS4 rather than EF, because of WMM Voice aggregation). TVs stay Best Effort; their adaptive bitrate adapts |
| Prove | Game p99, TV rebuffer count (should be 0), and fairness |

**4. Lag that is really Wi-Fi** (the LagLens differentiator)

| Step | What happens |
|---|---|
| Sense | The **internal leg** for the laptop rises while WAN use is low; station retries are up and MCS is down |
| Locate | **Wi-Fi (station X)**. WAN-only QoS (the rivals' design) would do nothing useful here |
| Act (bounded, reversible, with TTL) | Raise X's airtime weight (256 → 512); lower AQL for X only; if a slow 2.4 GHz TV is hogging airtime, lower its weight to 192. If 5 GHz looks clearly better *for this use and position*, send one 802.11v request |
| Prove | Station airtime share and Jain's index over airtime; call jitter. Revert if no gain |
| Fallback | On ath11k/Broadcom, detect the missing capability and use DSCP/WMM only |

**5. Separate SSIDs and bands**
- IoT on a WPA2, 2.4 GHz-only, isolated SSID with weight 128, so its chatter doesn't eat 5 GHz airtime.
- Phones and laptops on a dual-band "Home" SSID with gentle steering.
- Fixed gaming/work devices optionally on a 5 GHz "Fast" SSID.
- Beacon airtime reduced with `cell_density 2` on 2.4 GHz.
- **Gain is in airtime, not router CPU.** Shown on the real router (`06`).

**6. A second network (Plexo-style idea, done the QoS way)**
- Each WAN gets its own CAKE plus estimator.
- When the primary degrades, **only the interactive class** moves to the phone/5G path (nft marks + `ip rule`, per flow, sticky). Bulk stays, or offloads within a mobile data budget.
- Optional bounded duplication for a critical call (engarde idea).
- **No bonding in the demo** (`05`).

**7. Something goes wrong**

| Failure | Response |
|---|---|
| Bad policy (e.g. a 1 Mbps shaper) | Health predicate fails → auto-rollback to LKG within T s |
| Controller crash | Watchdog restores the static CAKE baseline |
| Reboot | Baseline comes back, because changes are runtime-only |

Every event is a Grafana annotation and a decision-log entry (K4 / K10).

**How the open-source tools add up**
- The **kernel (CAKE, IFB, nftables/conntrack, mac80211 airtime/AQL, hostapd)** does the enforcing.
- **ePPing, irtt, iw and tc stats** do the sensing.
- **nfstream + LightGBM + calibration** do the understanding.
- **cake-autorate / QoSmate / qosify / dscpclassify** are the deterministic baselines we must beat (C7).
- **flent, crusader, WebRTC getStats and vcaml** do the proving.
- **rpcd-style commit-confirmed, LibreQoS-style dry-run and LKG** give the safety envelope.
- **TR-181/USP (OBUSPA)** makes it speak the operator's language.
- Our own code is the glue no one has built: **split-RTT bottleneck location + cross-layer (WAN + Wi-Fi + path) bounded actions + proof**.

---

## Part E: consolidated top community lessons

1. **CAKE runs on one core.** Benchmark your exact box, and **don't use `cake_mq` on OpenWrt 25.12** (#22344) [V].
2. **Hardware flow offload bypasses SQM; WED bypasses AQL.** Turn both off on the paths you control [S].
3. **Shape egress at about 90–95% and ingress lower, with `ingress`.** Set overhead explicitly (fibre 44/84, +8 PPPoE, `docsis`) [V/S].
4. **Wash ISP DSCP, classify yourself, and restore marks on ingress via conntrack/`ctinfo`.** Apps and consoles rarely mark [V/S].
5. **Verify marks with tcpdump.** QUIC on 443 and offload silently bypass rules [V].
6. **Passive RTT is TCP-only.** Add irtt for UDP and one-way delay; use anycast reflectors; never use ISP hops or game servers [V].
7. **Cut fast and probe slowly, with intent-aware thresholds.** Budget CPU: autorate defaults pinned an Archer C7 at 100% [V].
8. **Airtime weights work only on mt76, ath9k and ath10k.** Detect capability and fall back. hostapd airtime modes 2/3 overwrite weights [V].
9. **802.11v is advisory, and IoT breaks on WPA3/steering.** Steer gently and keep IoT on a WPA2-only 2.4 GHz SSID. MAC randomisation breaks per-MAC policies [S].
10. **Most ML traffic-classification accuracy is leakage.** Split by session and day, drop IP/port features, and keep DPI offline only [S/V].
11. **Opaque smart QoS loses trust and "kills speed".** Show every action, its reason, its effect, throughput and CPU [S].
12. **Confirm on health, not on a human. Keep changes runtime-only so reboot equals baseline.** Dry-run first [V/S].
13. **netns + netem is reproducible but not faithful.** Use tbf for rate, label everything EMULATED, and test Wi-Fi on real hardware [S].
14. **In India, assume CGNAT, double NAT and /64-only IPv6,** and report latency *increase* under load [S].
15. **Speak the operator's language.** Map to TR-181/USP, and state the CAKE and airtime vendor-extension gap [V].

## Part F: corrections to earlier documents

- **`04` landscape:** `cake_mq` should be **avoided** on 25.12 (#22344), and cake-stats is a web UI, **not** a Prometheus exporter, so write our own.
- **`05` multipath:** mwan3 is iptables-based. On 25.12, use **pbr** or our own nft marks + `ip rule` for our policy. mwan3 remains a *conceptual* baseline (static weighted / failover).
- **`06` band/SSID:** corrected to `airtime_mode 0` with LagLens as the only owner of weights, `cell_density 2` on 2.4 GHz, a WPA2-only IoT SSID, the driver capability gate, WED off, and MAC re-binding.

---

## Part G: problem-side components, i.e. the traffic itself

These are the traffic types the brief names. Each row gives the protocol underneath, why it suffers, how LagLens recognises it without reading payload, and how it is treated. Facts are cited where found; otherwise they are marked [K].

| Traffic (brief) | Underlying tech | Why it suffers in a busy home | How LagLens recognises it (headers/timing only) | Treatment |
|---|---|---|---|---|
| **Video call** (Teams/Zoom/Meet/WhatsApp) | WebRTC/RTP over UDP (SRTP-encrypted), Opus audio in about 20 ms frames, video at 0.5–4 Mbps. Teams media ports 50000–50059, Zoom 8801–8803 [S]. Apps mark DSCP only when an admin configures it [S] | Jitter and delay from queues filled by downloads; loss on weak Wi-Fi | Symmetric bidirectional UDP; small packets about every 20 ms; steady rate; known port ranges as a *hint*. Header-only quality estimation is possible (vcaml) | Video/Voice tin (AF41 for video, EF only for audio-sized flows, because the WMM Voice queue doesn't aggregate) [S]; Wi-Fi airtime boost if the client is the bottleneck |
| **ISO / large download** | Many parallel TCP flows (CUBIC/BBR) or QUIC [K]; fills every buffer it can | It *causes* bufferbloat for everyone else | High packets per second, large packets, long-lived, many concurrent flows per host (dscpclassify: ≥10 connections = bulk [V]) | Bulk tin (≥6.25%, never starved); optional offload to a second WAN within a data budget |
| **Software updates / cloud backup** | TCP/QUIC, often **upload**-heavy (backup) [K] | Saturates the uplink, so ACKs and calls queue behind it | Sustained upload from one host; `bulk_trigger_pps`-style rule (qosify [V]) | Bulk tin on egress; "in-home uploader" verdict from the bottleneck locator |
| **Smart-TV streaming** (×3) | DASH/HLS adaptive bitrate over HTTPS/QUIC; segment bursts then idle [K]; 4K about 15–25 Mbps [S] | Bursts fight with calls; an unfair share makes one TV rebuffer | Periodic bursts from a CDN; medium-long flows; per-host steady average | Best-Effort tin with per-host fairness (`dual-dsthost`); verify no rebuffering |
| **Gaming** (console/PC) | Small UDP at a tick rate of about 20/60/128 pps (QoSmate [V]); consoles rarely mark DSCP [S]; cloud gaming (GFN) about 25 Mbps at 1080p60 and wants under 40–80 ms RTT [S] | Any queueing delay is felt directly; Wi-Fi retries cause spikes | Small packets, high and regular pps, bidirectional, UDP not on 443 from the console's IP | Video tin (CS4/AF41); Wi-Fi: per-station AQL lowered, airtime weight up during a "game" intent |
| **Voice** (VoIP/WhatsApp audio) | RTP/UDP, about 20 ms packets [V sqm-autorate note] | Jitter | Tiny, regular, bidirectional UDP | Voice tin (EF): small, so it fits the 25% Voice cap |
| **Web browsing** | Short TCP/QUIC bursts [K] | Page loads slow under load | Short flows, sparse | Best Effort; CAKE's sparse-flow boost already helps |
| **IoT / smart home** | Small, chatty TCP/UDP; mDNS/multicast; many devices are 2.4 GHz-only and break on WPA3 [S] | Low-rate devices eat 2.4 GHz airtime and multicast time | SSID/VLAN membership (IoT network) + low rate | IoT SSID/VLAN, airtime weight 128, multicast→unicast |

**The other "problem components"**

| Component | What it is | Covered in |
|---|---|---|
| **Bufferbloat** | Oversized queues in the modem/ISP box and the ISP network | A1, A4 |
| **The Wi-Fi performance anomaly** | Slow stations eat airtime | A5 |
| **Variable capacity** | DOCSIS/FWA/evening congestion; the 100→20 Mbps scenario | S4 |
| **Encrypted traffic** | You cannot read payload: K1, ECH | S2, `04` |
| **CGNAT and double NAT in India** | Shared IPv4 addresses and an ISP box we can't bridge | A1 |

---

## Part H: separate routers and multiple networks, and how open-source tools help

People often solve home lag by **adding boxes**. The table shows what each setup does to the problem, and what LagLens recommends.

| Setup | What actually happens | Open-source help | LagLens recommendation |
|---|---|---|---|
| **ISP box + our router** (double NAT) | Common in India when bridge mode is flaky [S]. The queue sits in the ISP box unless we shape below it. ISP-box Wi-Fi clients bypass our shaper | CAKE `ingress` + overhead settings; sqm-scripts | Our router is the only client of the ISP box; turn the ISP box's Wi-Fi off; shape at 85–95% (A1) |
| **Extra access points / mesh nodes** | Wireless backhaul roughly halves throughput per hop and adds latency (vendor/anecdotal) [S]; each AP has its own airtime and queues; gateway QoS can't see Wi-Fi contention at a remote AP | **usteer** (multi-node: nodes share client info) or **DAWN** (decentralised 802.11k/v) [V/S]; **prplMesh / RDK unified-wifi-mesh** (EasyMesh) [V]; **OpenWISP** to manage several OpenWrt APs [V]; per-AP mac80211 airtime fairness / AQL | **Wired backhaul**; same SSID on all APs with 11k/v; run the LagLens Wi-Fi agent on *each* OpenWrt AP and send its station stats to the controller; report per-hop RTT if mesh is used |
| **A separate router just for IoT/guests** | Isolates devices, but if it shares the same channel it still competes for airtime; two routers mean two NATs and no shared policy | VLANs + a separate SSID on **one** router (`06`); client isolation; mDNS reflector if casting crosses the boundary [S] | Prefer a **VLAN + SSID on the same router** (one policy point, one airtime scheduler) over a second box |
| **Two ISPs on two separate routers** (devices pick by Wi-Fi name) | Each device is stuck on whichever router it joined. No per-flow choice, no failover for a running call, two independent queues with no coordination | **pbr** (nftables-native policy routing), our own nft marks + `ip rule`, **cake-autorate per WAN** [V]; mwan3 is still iptables-based [V] | Put **both WANs on one router** so traffic is chosen **per class**: interactive flows on the steadier link, bulk on the other within a data budget, a call's failover in milliseconds (`05`) |
| **Phone hotspot as a second network** (Plexo-style) | Plexo speeds up only its own downloads by splitting files across interfaces [V]. A router cannot split arbitrary apps' traffic like that | USB tethering (`kmod-usb-net-rndis`; stability varies by release [S]); engarde for bounded duplication of a call [V]; OpenMPTCProuter only for full bonding via a VPS [V] | **Class-aware steering, not bonding**. Bonding adds relay latency (one OMR user: about 15 ms single line → about 30 ms bonded) [S] |
| **Buying a "gaming router" with built-in QoS** | Opaque features; users regain speed by switching off ASUS Adaptive QoS/Trend Micro; eero's equivalent is opaque [S] | OpenWrt + CAKE is the transparent alternative | Our transparency (show what changed, why, and the measured effect) is the selling point vs these products (S10) |

**Conclusion:** more boxes rarely help unless something **coordinates** them. LagLens's design point is **one policy brain**:
- It sees every WAN, the gateway queues and every AP's station statistics.
- It decides per flow and per device.
- It acts at the right place: a WAN shaper, a Wi-Fi airtime weight on a specific AP, or a path choice.
- Every action is bounded, reversible and verified.

---

## Part I: coverage index (every component, and where it is covered)

| # | Component | Underlying tech | Source(s) | Optimisation + community | How it solves the brief |
|---|---|---|---|---|---|
| 1 | Fibre/ONT/ISP box | GPON, OMCI, VLAN, PPPoE, CGNAT | A1 | A1 | A1, H |
| 2 | WAN port PHY/MAC/switch | Ethernet PHY, DSA switch, EEE, MTU | A2 | A2 | A2 |
| 3 | Router SoC/CPU/RAM/flash | Single-core CAKE limit, IRQ/RPS, memory, flash wear | A3 | A3 (device table) | A3, C |
| 4 | Offload engines | MediaTek PPE/WED, Qualcomm NSS | A3 | A3 | A3 |
| 5 | Kernel path / qdiscs | BQL, GSO split, netfilter, IFB, CAKE | A4 | A4 (exact commands) | D1–D3 |
| 6 | Wi-Fi radios and stack | mac80211 FQ-CoDel, DRR airtime, AQL, RFC 8325, drivers | A5 | A5, `06` | D4, D5 |
| 7 | Client devices | NIC roaming, TCP stack, apps, MAC randomisation | A6 | A6 | G |
| 8 | Traffic types (problem) | WebRTC, TCP bulk, DASH/HLS, game UDP, IoT | G | G | G, D |
| 9 | Second WAN / relay | Tethering, FWA, pbr, engarde, MPTCP | `05`, S7, H | `05`, H | D6, H |
| 10 | Separate routers / mesh | usteer, DAWN, EasyMesh, OpenWISP, VLANs | H | H | H |
| 11 | Collector (S1) | ePPing, irtt, tc stats, iw | B | B | D |
| 12 | Classifier (S2) | nfstream + LightGBM + calibration | B | B | D1, D3 |
| 13 | Correction store (S3) | Overrides + labels | B | B | K5 |
| 14 | Capacity estimator (S4) | Delay control + change-point | B | B | D2 |
| 15 | Bottleneck locator (S5) | Split RTT + station stats | B | B | D4 |
| 16 | Policy engine (S6) | Reconcile loop + guardrails | B | B | D |
| 17 | Enforcers (S7) | CAKE, ctinfo, nft timeout sets, airtime, 11v, ip rule | B, A4 | B | D1–D6 |
| 18 | Safety manager (S8) | Commit-confirmed, LKG, watchdog | B | B | D7 |
| 19 | QoE verifier (S9) | flent, crusader, RPM, WebRTC stats, vcaml | B | B | D |
| 20 | Intent API/UI (S10) | REST, TTL boosts, MQTT/HA | B | B | C5, O5 |
| 21 | Dashboard (S11) | Own exporter + Prometheus/Grafana | B | B | O3 |
| 22 | Test harness (S12) | netns, netem + tbf, flent batch | B | B | O4, O8 |
| 23 | Data store (S13) | JSONL decision log, TSDB | B | B | K7, K10 |
| 24 | Test servers (H6) | irtt/netserver self-hosted | B | B | K7 |
| 25 | Operator management (P4) | TR-181, TR-369/USP, OBUSPA | B | B | O6 |

**Known gaps in the evidence (stated plainly)**
- **Reddit** was blocked for direct reading and largely refused by the search tool. Reddit content appears only via a few mirror links, so community points rely mostly on the OpenWrt forum, GitHub issues, vendor forums (SNB, eero, TP-Link, GL.iNet) and TechEnclave, via search summaries.
- **Devpost:** no comparable QoS hackathon project was found.
- Every [S] item should be re-checked before it goes on a slide.
