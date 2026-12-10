# CS3 Adaptive QoS: open-source landscape mapped to the problem statement

*Survey date 29 Oct 2026. Four parallel research tracks: (1) queueing/enforcement, (2) measurement/estimation/testbeds, (3) classification/ML, (4) Wi-Fi/gateway/intent/ops. About 170 tools, posts and papers were checked. Companion to `02_cs3_innovation_playbook.md` (the LagLens concept).*

## How to read this

**Tags**
- **[V]** means read directly: repo cloned or its README/LICENSE/source/tags read, or PyPI JSON.
- **[S]** means from search-engine summaries only.
- **[K]** means background knowledge that was not re-fetched.
- Re-check [S]/[K] before putting anything on a slide.

**Hosts the session proxy blocked:** openwrt.org, forum.openwrt.org, kernel.org, w1.fi, arXiv, Zenodo, unb.ca, datatracker.ietf.org, bufferbloat.net and the GitHub API. Forum and IETF content is therefore [S]. Where a tool lives on one of these hosts, its GitHub mirror was used instead.

**"Latest"** means the newest tag or release found, otherwise the date of the last commit.

**Clause IDs** (from the CS3 brief, `problems/Case Study 3_…pdf`)

| ID | Clause |
|---|---|
| C1 | Classify traffic without reading payloads |
| C2 | Estimate link capacity |
| C3 | Queueing and shaping |
| C4 | Verify the user experience improved |
| C5 | Temporary user intent, with fairness |
| C6 | Independently testable modules |
| C7 | AI must beat a deterministic baseline |
| K1 | No decryption |
| K2 | Linux tc or another open enforcement mechanism |
| K3 | IPv4 and IPv6 |
| K4 | Rollback; no starvation |
| K5 | Classifier confidence and correction |
| K6 | Licences documented |
| K7 | Reproducible data and impairments |
| K8 | Emulation labelled as emulation |
| K9 | No secrets in the repo |
| K10 | Bounded, observable, reversible remediation |
| O1 | Estimators |
| O2 | Policy engine |
| O3 | Dashboard: latency, jitter, loss, throughput, queue depth, fairness |
| O4 | Baseline-vs-optimised experiments |
| O5 | Intent API/UI |
| O6 | Architecture |
| O7 | Setup guide with versions |
| O8 | Scripted demo |
| O9 | Known limitations |
| E1 | Classification and estimation accuracy |
| E2 | Latency, jitter and loss reduction |
| E3 | Fairness |
| E4 | Adaptation speed and stability |
| E5 | CPU overhead and reproducibility |

---

## 1. Bottom line: the 12 findings that matter most

1. **Industry already ships "adaptive QoS = CAKE + cake-autorate".** Plume's open-source OpenSync has an `AdaptiveQoS` OVSDB table whose backend writes a cake-autorate config, `OSN_BACKEND_ADAPTIVE_QOS_CAKE_AUTORATE`. [V] [opensync](https://github.com/plume-design/opensync)
   - That is your **deterministic C7 baseline**, and it is industry-grade. An "AI" that doesn't beat it has nothing to show.
2. **cake-autorate is a fully specified baseline.** Its defaults are documented: delay threshold 30 ms, "3 of 6" bufferbloat detection, rate cuts ×0.99–0.75, refractory periods 300 ms / 1 s, and minimum rate on ping loss. [V] [cake-autorate](https://github.com/lynxthecat/cake-autorate)
   - A cautionary post-mortem: wanctl's author built a custom 20 Hz controller, ran many RRUL A/B tests, found cake-autorate **matched or beat it, and retired the custom one**. [V] [wanctl](https://github.com/kevinb361/wanctl)
   - Plan your C7 claim honestly.
3. **CAKE's `diffserv4` tins already guarantee no starvation (K4).** Thresholds from the kernel source: Voice 25%, Video 50%, Best Effort 100%, Bulk 6.25%. Every tin can borrow idle capacity. [V]
4. **"Prioritise my work call for 1 h" already exists as a primitive.** qosify's ubus `add` takes `ipv4[]`, `ipv6[]`, `dscp` and **`timeout`**, so the boost expires inside the kernel even if your controller dies (C5, K4, K10). [V] [qosify](https://github.com/openwrt/qosify)
5. **OpenWrt has native commit-confirmed rollback.** rpcd's ubus `uci apply {"rollback":true,"timeout":N}` auto-reverts unless you call `confirm` (default 60 s). That is K10 out of the box. [V] [rpcd](https://github.com/openwrt/rpcd)
6. **Per-station Wi-Fi airtime weights are real and scriptable.** `iw dev wlan0 station set <MAC> airtime_weight <w>` (default 256) uses `NL80211_ATTR_AIRTIME_WEIGHT`. The mt76 driver advertises `AIRTIME_FAIRNESS` and `AQL`. [V] [mt76](https://github.com/openwrt/mt76)
   - This is the actuator LagLens needs. Whether `mac80211_hwsim` honours it is still unverified.
7. **TR-181 `Device.QoS` maps to Linux tc in open source.** prpl's `tr181-qos` with `mod-qos-tc` does it. [V] [tr181-qos](https://gitlab.com/prpl-foundation/components/core/plugins/tr181-qos)
   - TR-181 (Issue 2 Amd 21) has **no CAKE/FQ-CoDel/L4S** enumerations and **no airtime-weight** parameter, so you need vendor extensions (`X_…`). That is a sharp "standards gap" slide for MCV judges. [V] [device-data-model](https://github.com/BroadbandForum/device-data-model)
8. **The Broadband Forum's open TR-369 agent measures capacity.** obuspa implements `Device.IP.Diagnostics.IPLayerCapacity()` by running OB-UDPST (TR-471, RFC 9097/9946). [V] [obuspa](https://github.com/BroadbandForum/obuspa), [obudpst](https://github.com/BroadbandForum/obudpst)
   - This gives you standards-based ground truth for your capacity estimator (C2, E1).
9. **nDPI exposes a per-flow confidence enum** (`MATCH_BY_PORT`, `DPI`, `DPI_AGGRESSIVE` …, `CUSTOM_RULE`), and user rules become `CONFIDENCE_CUSTOM_RULE`. [V] [nDPI](https://github.com/ntop/nDPI)
   - That is a ready deterministic baseline for C1 and K5.
   - Caveat: nDPI derives QUIC Initial keys to read the SNI, which is technically decryption (K1). Disable it or declare it.
10. **Deep models are not the answer to C1.** Two 2025 papers find that "a simple shallow baseline beats all" once dataset shortcuts are removed (SIGCOMM 2025 "Sweet Danger of Sugar"; "When Simple Model Just Works"). [S]
    - Encrypted Client Hello (ECH) is eroding SNI. Use **LightGBM on packet sizes and timing**, with conformal confidence from MAPIE/crepes. [V]
11. **Licence trap: JA4+.** Only plain JA4 is BSD-3. JA4S/H/L/X/T/SSH are under the FoxIO License 1.1, **non-commercial, patent pending**. [V] [ja4](https://github.com/FoxIO-LLC/ja4)
    - Fine for a hackathon. For anything Tata Elxsi might productise, use plain JA4 or nothing.
12. **There is an open "iCX-like" stack:** OpenWISP (OpenWrt fleet plus ping/iperf3/Wi-Fi-client checks) and Oktopus (open TR-369 controller) with obuspa. [V]
    - It is useful for the operator tier of the architecture (O6).

### Recommended reference stack for Round 2 (laptop testbed plus optional mt76 router)

| Layer | Pick | Why | Clauses |
|---|---|---|---|
| Enforce (WAN) | CAKE `diffserv4 dual-*host nat` via sqm-scripts 1.8.0; IFB + `act_ctinfo` for download | Inspectable, dual-stack, no-starvation tins | C3 K2 K3 K4 |
| Enforce (Wi-Fi) | mac80211 airtime weight via `iw`; hostapd `airtime_mode` | Acts where WAN shaping can't | C3 C5 E3 |
| Intent | qosify-style timed DSCP entries, or nftables sets with `timeout` | Self-expiring boost | C5 K4 K10 O5 |
| Capacity | cake-autorate (baseline) vs your estimator; OB-UDPST for ground truth | Honest C7 comparison | C2 C7 E1 E4 |
| Classify | nfstream features → LightGBM → MAPIE/crepes; nDPI confidence as baseline | Payload-free, calibrated, correctable | C1 C7 K1 K5 E1 |
| Sense/prove | ePPing (passive RTT), irtt (VoIP-like probe), aiortc/WebRTC getStats, dash.js | Real QoE, not pings alone | C4 E2 |
| Testbed | netns + netem/tbf (tcconfig JSON); Mininet-WiFi + wmediumd for Wi-Fi (labelled emulation); flent RRUL | Reproducible, scripted | O4 O8 K7 K8 |
| Safety | Transactional `tc -batch`/`nft -f` + last-known-good; rpcd `uci apply rollback/confirm`; guardrails in a small checker (OPA on the edge tier) | Bounded and reversible | K4 K10 C6 |
| Dashboard | cake-stats (per-tin JSON) + node_exporter qdisc/CPU → Prometheus → Grafana (AGPL; unmodified) | All O3 metrics, plus E5 | O3 E3 E5 |
| Ops/standards | TR-181-shaped policy JSON; obuspa as a USP agent (stretch) | Speaks MCV's language | O6 O5 |
| Hygiene | gitleaks, sops, REUSE/scancode | K9/K6 evidence | K6 K9 |

---

## 2. Tools by layer: what each is, and how it helps CS3

### A. Enforcement: queueing and shaping (the "act" layer)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **CAKE** (`sch_cake`) [V] | GPL-2.0 OR BSD-3; mainline since 4.19 | Shaper + COBALT AQM + diffserv tins + per-host fairness + NAT awareness + overhead compensation | Core enforcement (C3/O2/K2). Tins give no-starvation (K4). `dual-srchost/dsthost nat` gives per-device fairness (E3: 3 TVs + game). `tc qdisc change … bandwidth X` is the live actuator for C2. `tc -s` per-tin delay/drops/backlog feeds O3 | One CPU core per instance (an IPFire report: about 190 vs 650 Mbit/s for fq_codel on a Celeron [S]). Shape at 80–95% of line rate. Hardware NAT offload bypasses it. Ingress tins need DSCP restored |
| **cake_mq** [V usage, S kernel] | GPL-2.0; reportedly Linux 7.0, backported to OpenWrt 25.12 [S] | Multi-queue CAKE with shared shaper state | E5: removes the single-core limit | **Avoid on OpenWrt 25.12:** open issue [#22344](https://github.com/openwrt/openwrt/issues/22344) shows about 10× regressions, and MediaTek drivers use one TX queue (see `08`) |
| **fq_codel** [K] | GPL-2.0; mainline | Flow-queueing + CoDel (no shaping) | Cheap leaf under HTB/HFSC; a strong baseline arm (C7/O4) | No tins, so priority must come from the parent classes |
| **HTB** [K] | GPL-2.0 | Hierarchical rate/ceil with borrowing | Explicit per-class guaranteed minimums give a provable no-starvation bound (K4); per-device/intent classes (C5) | Root lock limits it to one core; tree edits must be atomic (`tc -batch`) |
| **HFSC** [K] | GPL-2.0 | Separate real-time and link-share curves | Hard latency bound for a "work call" class (C5) while others keep link-share (K4) | Hard to configure correctly |
| **sch_fq + EDT (eBPF)** [V] | GPL-2.0+; bpf-examples, 2026-10-20 | BPF stamps departure time, fq enforces it | Lock-free per-class pacing (C3/E5): a production path | Stretch only; needs a recent kernel and libbpf |
| **DualPI2 / L4S**, TCP Prague, udp_prague [V/S] | GPL-2.0; udp_prague Apache-2.0; mainline from 6.17 | Coupled dual-queue AQM for ECT(1) traffic | Optional experiment arm vs CAKE (C7/E2); future-proofing (O9) | No benefit unless apps send ECT(1); OpenWrt 25.12 is on 6.12 |
| **netem** [K] | GPL-2.0 | Delay/jitter/loss/rate impairment | Test-bench impairments (K7/O8), labelled as emulation (K8) | Not an enforcement tool; keep it off the CAKE interface |
| **IFB + act_mirred + act_ctinfo** [V usage] | GPL-2.0 | Ingress redirect; restore DSCP from conntrack | Download shaping (most home traffic) with classification state from conntrack, not payload (C3/K1/K3) | Extra CPU; must shape below line rate |
| **tc-bpf examples** (`tc-basic-classifier`, `pping`, `preserve-dscp`, `netstacklat`) [V] | GPL-2.0(+), per-file SPDX | eBPF classifier skeleton; passive RTT | Header-only classifier (C1/K1); passive RTT (C4) | Needs BTF/libbpf; pping covers TCP+ICMP only |
| **xdp-cpumap-tc** [V] | GPL-2.0 / BSD-2 | XDP cpumap + per-queue HTB | Scale-out path (E5); LibreQoS v2 design | Not needed at home rates |
| **sqm-scripts** [V] | GPL-2.0-only; v1.8.0 | `piece_of_cake`, `layer_cake`, `simple` (HTB+fq_codel) setups; systemd or OpenWrt | Ready **static baseline** (C7/O4); `stop-sqm` gives a known safe state (K10); easy O7 versioning | Static rates only |
| **luci-app-sqm** [V] | Apache-2.0 | LuCI UI for sqm | Quick O5/O3 UI on OpenWrt | Configuration UI, not a dashboard |
| **qosify** [V] | GPL-2.0+; last 2026-10-15 | eBPF DSCP marker + CAKE. Rules by port/IP/DNS regex; heuristics `prio_max_avg_pkt_len` and `bulk_trigger_pps`; ubus `add`/`remove`/`dump`/`get_stats` | **Timed intent** (C5) with auto-expiry (K4/K10); dual-stack maps (K3); header/DNS-only classification (C1/K1) | OpenWrt-specific; heuristics have no confidence score (you add K5) |
| **QoSmate** [V] | GPL-3.0; v1.9.0 | HFSC/CAKE/hybrid/HTB with nftables DSCP rules, timed IP sets, built-in autorate (cut 15% if latency rises more than 10 ms, +2% at ≥75% load, refractory 3 s / 1 s) | A second documented deterministic controller for C7; timed sets for C5; warns "prioritising too much = no prioritisation" (C5/K4) | GPL-3.0; release tag and Makefile version disagree, so pin a commit |
| **dscpclassify** [V] | GPL-2.0; v2.0.2 | nftables conntrack classifier: bulk-client detection → LE, parallel high-throughput (Steam) → AF13, ignores client CS6/CS7 | Rule baseline for C1/C7; user rules act as correction (K5); anti-abuse rule (K4) | OpenWrt-only; threshold heuristics |
| **cake-qos-simple** [V] | **No licence** | Minimal CAKE + IFB + conntrack DSCP restore | Template to *read* | Can't copy code (K6) |
| **SimpleHFSCgamerscript** (routerperf) [V] | GPL-3.0; superseded by QoSmate | HFSC real-time class for game/VoIP | Background for an HFSC "call" class (C5) | Superseded |
| **nft-qos** [V/S] | GPL-2.0 | Per-IP policing | Not real QoS | Missing from packages master/25.12 [S]; avoid |
| **FreshTomato QoS** [V] | GPL-3.0; 2026.4 | HTB classes or CAKE on Broadcom firmware | Lesson for O9: QoS and hardware NAT (CTF/FastNAT) are mutually exclusive | Broadcom/legacy kernels |
| **IPFire** [S] | GPL; CU201 | CAKE-based QoS since CU163 | CPU-cost anecdote for E5 | Licence version not verified |
| **OPNsense shaper** [V] | BSD-2; 26.7.7 | FreeBSD dummynet FIFO/DRR/QFQ/FQ-CoDel/FQ-PIE | Non-Linux open alternative (K2) | No CAKE |
| **pfSense limiters** [V/S] | Apache-2.0 | dummynet FQ_CODEL limiters | Same as OPNsense | Version info conflicts |
| **DD-WRT** [S] | GPL | HFSC/HTB QoS | Low value | No reachable docs |
| **LibreQoS** [V] | GPL-2.0; v2.2 stable, v3.0.7-beta | ISP-scale CAKE per subscriber. *StormGuard* (adaptive rates with `dry_run`, minimum floors, CSV decision log, restore on disable), *TreeGuard* (CAKE↔fq_codel switching under CPU guardrails), *QoO* outcome scoring, v3 last-known-good boot | **Design patterns for K10** (dry-run shadow mode, floors, audit log, LKG rollback), C4 (QoO), O3 | Not for home routers; v3 dataplane is DPDK, not tc |
| **PURPLE** [V] | GPL-2.0 | BLUE-style estimator that sets CAKE bandwidth on wireless links | An alternative estimator arm for C2/C7 | Tied to airOS; README itself recommends cake-autorate |
| **Firewalla box** [V] | AGPL-3.0 | HTB + fq_codel/cake on IFB; per-class latency/drop injection | Commercial precedent for impairment injection (K7) | AGPL |

### B. Capacity estimation and adaptive controllers (C2, C7, E4)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **cake-autorate** [V] | GPL-2.0; tag v3.2.2, CHANGELOG 3.5.0 (2026-03), commit 2026-10-29 | Bash daemon: load + OWD/RTT from reflectors (fping, ICMP type-13, irtt streaming) → CAKE rate between min/base/max. MQTT/Home Assistant export, `bench_cpu.sh` | **The C7 baseline** for the 100→20 Mbps scenario. Log lines give an estimate trace to score against ground truth (E1/E4). Min/max clamps and fallback on ping loss (K10) | Run as a separate process (GPL); needs reflectors (host your own in the testbed); master branch is development |
| **sqm-autorate** (Lua) [V] | MPL-2.0; v0.6.1 | OWD-based CAKE adjuster with a `ratecontrol` plugin hook | Second baseline; the plugin hook is a clean module seam for your controller (C6) | Mostly dependency bumps lately |
| **Gargoyle ACC `qosmon`** [V] | GPL-2.0+; 1.14.0 | 2010 ping-driven state machine (CHECK/INIT/ACTIVE/MINRTT/IDLE) adjusting the HFSC link limit; last-good limits per mode | Design reference: proportional cuts, capped ramp ("or instability will be introduced" [S]), MINRTT when a real-time class is active, a natural "intent mode" (C5/E4/K10) | Old design |
| **tsping** [V] | BSD; 2023 | ICMP timestamp pinger for one-way delay | Separates upload vs download congestion (C2) | Dormant |
| **OB-UDPST** (TR-471) [V] | BSD-3; v9.1.0 | Standard UDP IP-layer capacity test with receiver feedback; eBPF merged | **Ground truth for capacity** (C2/E1), better than TCP speed tests | Saturates the link; calibration only |
| **ndt7-client-go** [V] | Apache-2.0; v0.10.1 | M-Lab speed test | Sanity check on a real WAN (C2) | Public platform; data terms go in O9 |
| **Cloudflare speedtest** [V] | MIT; v1.15.0 | Browser test including *loaded latency* | User-side C4 check | Depends on Cloudflare's edge |
| **sivel/speedtest-cli** [V] | Apache-2.0; 2021 | Ookla CLI | Avoid (unmaintained; Ookla terms) | — |

### C. Measurement and QoE verification (C4, E2, O3)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **flent** [V] | GPL-3.0; v2.3.0 | Wraps netperf/iperf/ping/irtt: `rrul`, `rrul46`, `voip-rrul`, `tcp_ndown`, `rtt_fair`, `qdisc-stats` | Scripted before/after runs (O4/O8); IPv6 (K3); fairness tests (E3); `.flent.gz` data for reproducibility (K7) | Needs a netperf server |
| **crusader** [V] | MIT/Apache-2.0; v0.3.2 | Rust throughput + latency + loss under load; latency monitor | Lighter C4/E2 tool | Fewer tests than flent |
| **goresponsiveness** [V] | GPL-2.0; 2024 | IETF RPM ("responsiveness") client | A user-facing score (C4). The draft's Low/Medium/High confidence by stability (MAD = 4 intervals, SDT = 5%) is a citable K5 pattern | Quiet since 2024; needs an RPM server |
| **irtt** [V] | GPL-2.0; v0.9.2 | Isochronous UDP RTT/OWD with DSCP and JSON output | "Synthetic work call" probe (e.g. 20 ms, small packets, EF) per class (C4/E2); used by cake-autorate (C2); IPv6 | OWD needs synchronised clocks (trivial inside netns) |
| **iperf3** [V] | BSD-3; 3.22 | Bulk TCP/UDP | The ISO download (`-R -P4`); per-stream JSON for Jain's index (E3) | One test per server port |
| **netperf** [V] | MIT-style; 2.7.0 | Load generator under flent | O4 | — |
| **LibreSpeed** [V] | LGPL-3.0; v6.3.1 | Self-hosted speed test + `stability.html` | In-home user check (C4/O3) | Thin on latency under load |
| **SmokePing** [V] | GPL-2.0; v2.9.0 | Long-term latency "smoke" graphs, IRTT probe | Simple O3 alternative | Not real-time |
| **ePPing** (bpf-examples/pping) [V] | GPL-2.0+; 2026-10-20 | eBPF passive per-flow RTT; `--aggregate` per subnet; JSON output | **Real-traffic RTT per device, header-only** (C4/K1/K3/E5); basis of LagLens split-RTT | TCP needs timestamps; no QUIC/UDP yet; needs root/BTF |
| **pping** (pollere) [V] | GPL-2.0 | Original libpcap passive ping | Cite only ("no longer active") | — |
| **bcc tcprtt** [V] | Apache-2.0; v0.37.0 | Kernel sRTT histograms | App-side cross-check on client namespaces | Host-local only |
| **ntopng** [V] | GPL-3.0; 7.0 | nDPI flow/host dashboards | Cross-check and screenshots (O3) | DPI (K1 caveat); separate process |
| **aiortc** [V] / **Pion** [V] / **WebRTC samples** [V] | BSD-3 / MIT / BSD-3; 1.15.0 / v4.2.26 / 2026-07 | Scriptable WebRTC calls (Python/Go/headless Chromium) | **App-truth "work call"**: getStats jitter, loss, freezes (C4/E2); encrypted SRTP, so the classifier sees only sizes and timing (K1) | Emulated calls (K8) |
| **dash.js** [V] / **Shaka Player** [V] | BSD-3 / Apache-2.0; v5.2.1 / v5.3.3 | DASH/HLS players | The "3 TVs": bitrate, buffer, stalls (C4/E2/E3) | Needs a local DASH server |
| **Puffer** [V/S] | No LICENSE file; data via puffer.stanford.edu | Live ABR study with open daily data (`tcpi_delivery_rate`, buffer, rebuffer) | Data to validate a throughput predictor vs EWMA (C7/E1) | Big; licence unclear |
| **Pensieve** [V] | MIT; 2017 | RL-based ABR | Precedent citation for C7 | Unmaintained |
| **VMAF** [V] | BSD-2-Patent; v3.2.1 | Perceptual video quality | Optional offline QoE (C4) | CPU-heavy |
| **Argus** [V] / **pmacct** [V] / **softflowd** [V] | GPL-3 / GPL-2(+ISC) / BSD | Flow audit / accounting to SQL/Kafka / NetFlow-IPFIX export | Per-host byte counters for Jain's index (E3) and the K4 starvation check; device→edge export (O6) | — |

### D. Emulation, testbeds and traffic generators (O4, O8, K7, K8)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **netns + netem/tbf/cake** (iproute2) [K] | GPL-2.0 | Three namespaces (clients / router / ISP) joined by veth pairs | Lowest-friction testbed; `tbf rate 100mbit→20mbit` reproduces scenario 2; dual-stack (K3) | Commit the exact commands and kernel version (K7/O7) |
| **tcconfig** [V] | MIT; v0.30.1 | `tcset`/`tcshow` (JSON)/`tcdel` wrappers | Impairments as JSON in the repo (K7); reset step (O8) | Only on the emulated ISP link |
| **Mininet** [V] | BSD-3; 2.3.0 | Python topology API | Scripted multi-host scenarios (O4/O6) | Quiet since 2023 |
| **Mininet-WiFi** [V] | Mininet BSD-style; tag v2.4.3, code "2.7", commit 2026-10-21 | APs and stations on mac80211_hwsim + wmediumd | **Wi-Fi bottleneck scenarios** (W1–W4 in playbook 02), labelled emulation (K8) | Airtime-weight support under hwsim unverified |
| **wmediumd** [V] | GPL-2.0; 2021 | SNR/loss medium model for hwsim | Distance/interference emulation (K7) | Upstream dormant; Mininet-WiFi uses a fork |
| **Containernet** [V] | BSD-style; v3.1 | Docker containers as Mininet hosts | Each home device as a container (C6/O6) | — |
| **CORE** [V] | BSD-style; 9.2.1 | GUI + Python emulator | Visual architecture demo (O6) | Heavier |
| **ns-3** [V] + **ns3-gym** [V] | GPL-2.0; ns-3.49 / 1.0.2 | Simulator (FqCoDel/FqCobalt/FqPie/TBF/Prio; **no CAKE**) + Gym RL interface | Train or compare an RL/BO controller across thousands of runs (C7/E4), labelled simulation (K8) | Gap between simulation and real hardware; validate on netns |
| **Mahimahi** [V] | GPL-3.0; v1.0 | Trace-driven link shells + cellular traces | Realistic capacity-over-time traces (E1/E4/K7). Convert them into a `tc change` schedule so your own CAKE stays in the path | No IPv6 found in its source |
| **Pantheon/observatory** [V] | No licence file; Python 2.7 | Congestion-control testbed + calibrated traces | Trace data only (K6 provenance) | — |
| **Shadow** [V] | BSD-style; v3.3.0 | Deterministic simulator of real binaries | Mention only: qdiscs are not in its path | — |
| **D-ITG** [S] | not verified | Packet-level traffic generator (IPv4/IPv6) | "Gaming device" small-UDP traffic (O4) | Site last updated 2013 |
| **TRex** [V] | Apache-2.0 (+GPL parts); v3.0.7 | DPDK traffic generator | Overkill for a laptop | — |
| **Ostinato** [V] | — | GitHub repo emptied | **Avoid** (K6 risk) | — |

### E. Payload-free classification (C1, K1, K5, E1)

| Tool | Licence · latest | What it is | How it helps CS3 | Payload / licence caveats |
|---|---|---|---|---|
| **nDPI** [V] | LGPL-3.0; 6.0 | Protocol/app identification with categories (VOIP, VIDEO, STREAMING, GAME, DOWNLOAD_FT, SW_UPDATE…) mapping onto CAKE tins; `ndpi_confidence_t` enum | **Deterministic baseline** (C7), built-in confidence + custom-rule correction (K5), IPv6 | DPI on first packets; derives QUIC Initial keys to read SNI. Disable that or declare it (K1) |
| **nfstream** [V] | LGPL-3.0+; 6.6.0 | Python flow meter, early-packet statistics (`splt_analysis`), live ML hook; nDPI can be switched off | Feature extractor for the ML path (C1/O1), unit-testable on pcaps (C6) | Python overhead on a real CPE |
| **netifyd** [V] | GPL/LGPL + commercial | nDPI-based agent packaged for OpenWrt | "Router-native" classification story | Some plugins proprietary |
| **Zeek** [V] / **Suricata** [V] | BSD-3 / GPL-2.0; v9.0.1 / 8.0.7 | Metadata logs (conn/ssl/quic; eve.json) | **Offline ground-truth labelling** of lab captures (E1/K7), never the production classifier | Heavy; IDS features unnecessary |
| **JA4** [V] | **JA4 BSD-3; rest of JA4+ FoxIO 1.1 (non-commercial)** | TLS/QUIC ClientHello fingerprints | Client-app hint independent of SNI (C1), user-editable map (K5) | Handshake metadata only; outer hello survives ECH; **licence trap** for JA4+ |
| **JA3** [V] / **Joy** [V] | BSD | Legacy fingerprint / superseded by Mercury | Avoid | Unmaintained |
| **Mercury** [V] | BSD-style; 2.21.0 | Fast metadata/fingerprint capture to JSON | Permissive alternative to JA4+ | Handshake metadata |
| **CICFlowMeter** [V] | MIT; Python port "not maintained" | About 80 bidirectional flow features | Reuse CIC-format models | Prefer nfstream |
| **Tranalyzer2** [S] | GPLv2 (conflicting reports) | Plugin flow exporter | Alternative extractor | Host blocked |
| **ipfixprobe** [V] | BSD-3; v5.8.0 | CESNET IPFIX probe with packet-sequence export | Same features as CESNET datasets, so training matches serving (E1) | — |
| **tshark/Wireshark** [V] | GPL-2.0+; 4.6.9 | Dissectors (SNI/ALPN/QUIC) | Lab labelling (E1) | Lab only |
| **nPrint** [V] | Apache-2.0; v1.2.1 | Bit-level header representation | Configure headers-only (C1/K3) | nprintml stale |
| **FlowPic / tcbench** [S/V] | tcbench MIT | Size×time histogram image → CNN; replication framework | Payload-free "AI" variant (C7) | Official FlowPic code not found |
| **ET-BERT** [V], **Deep Packet** [V] | MIT | Byte-level transformers/CNNs | **Counter-examples** only: they read encrypted payload bytes (conflicts with C1's spirit) and are shown to rely on shortcuts | GPU-bound |
| **YaTC, NetMamba(+), TrafficLLM** [V] | **No licence files** | Recent pre-trained traffic models | Cite in related work only | No reuse grant (K6) |
| **MIETT, netFound** [V] | MIT | Flow-level transformer; burst-metadata foundation model | Related work | Heavy |
| **cesnet-datazoo / cesnet-models** [V] | BSD-3 code; data licence [S] | Loaders for CESNET-TLS22 (191 apps), QUIC22 (102), TLS-Year22, QUICEXT-25; time and unknown-class splits; pre-trained models | Reproducible public split (K7), "abstain on unknown" evaluation (K5) | ISP backbone traffic, not a home; map apps to QoS classes yourself |
| **Datasets**: ISCX VPN-nonVPN, UTMobileNet21 (GPLv3), MIRAGE-2019 (**CC BY-NC-ND**) [S] | various | Benchmarks | E1 comparisons | Known capture discrepancies; generate and publish your own home-lab data (K7) |
| **Treelite** [V] / **emlearn** [V] / **m2cgen** [V] | Apache-2.0 / MIT / MIT; 4.8.1 / 0.23.2 / 0.10.0 | Compile trees to C, a C header, or plain code | Classifier as a µs-scale C module on the router (E5); inspectable generated code (K2) | m2cgen stale |
| **ONNX Runtime + skl2onnx** [V] | MIT / Apache-2.0; 1.31.1 | Portable inference | Fine on the x86 edge box | Too big for a CPE |
| **LightGBM / XGBoost** [V] | MIT / Apache-2.0; 4.7.0 / 3.4.x | Gradient-boosted trees | **Recommended "AI" classifier** (C1/C7/E1) | — |
| **Planter** [V] (+ IIsy [V], pForest/Taurus [S]) | Apache-2.0 | Trees/SVM/NB → P4 (BMv2/P4Pi) | Line-rate first-packet tagging; stretch goal, labelled emulation (K8/E5) | BMv2 is a software switch |

### F. AI controllers, tuning, change-points, confidence and correction (C2, C7, K5, K10)

| Tool | Licence · latest | How it helps CS3 | Caveats |
|---|---|---|---|
| **ruptures** [V] | BSD-2; 1.1.10 | Offline change-point detection on capacity/RTT series; label the 100→20 step for E1/E4 scoring | Offline |
| **bayesian_changepoint_detection** (BOCPD) [V] | MIT; v1.2.1 (install from git) | Online step detection; run-length posterior = confidence in the capacity estimate (C2/K5) | PyPI stale |
| **river** [V] | BSD-3; 0.26.1 | Streaming ADWIN/Page-Hinkley drift detection (C2/E4); classifier drift (K5) | — |
| **MAPIE** [V] / **crepes** [V] | BSD-3; 1.6.0 / 0.9.1 | Conformal prediction sets: singleton = confident; set spanning tiers = abstain → Best-Effort + ask the user (K5); Mondrian per-class coverage for a rare voice class | — |
| **cleanlab** [V] / **modAL** [V] | Apache-2.0 / MIT; 2.9.0 / 0.4.2.1 | Audit user corrections and lab labels; choose which flows to ask about (K5 correction loop) | Pin recent cleanlab (old versions were AGPL [K]); modAL stale |
| **Ax/BoTorch** [V] / **SafeOpt** [V] / **scikit-optimize** [V] | MIT / MIT / BSD-3 | Constrained or safe Bayesian optimisation of slow-loop parameters (shaper % of estimate, tin shares) with constraints like "bulk ≥ 10%", "p95 voice ≤ X" (C7/K4/K10) | 10–30 trials, so slow loop only; SafeOpt and skopt stale |
| **ns3-gym** [V], **Park** [V] | GPL-2.0 / MIT | RL training environments (C7) | Simulation (K8); Park stale |
| **LFQ** (DRL per-flow buffer sizing) [V] | GPL-2.0 | DRL queueing comparison point | Don't deploy |
| **Aurora, Orca, Sage** [V] | Apache-2.0 / MIT | Endpoint congestion control, not router QoS. Orca's "classic + learned" hybrid supports a bounded-AI-over-deterministic-floor design (K10) | Kernel patches |

### G. Wi-Fi layer (the LagLens differentiator)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **mac80211 airtime scheduler + AQL** [V] | GPL-2.0 (kernel) | Per-station DRR airtime scheduler; AQL caps queued airtime. `NL80211_ATTR_AIRTIME_WEIGHT`; per-station debugfs `airtime`/`aql` | Enforcement on the Wi-Fi hop that WAN tc can't reach (C3/K2); weights shift shares without starvation (K4/E3); per-station airtime as an O3 metric; boost the work laptop (C5) | Only on drivers with `AIRTIME_FAIRNESS`; weights ignored when a station isn't backlogged |
| **iw** [V via mirror] | not verified | **`iw dev wlan0 station set <MAC> airtime_weight <w>`** (default 256; read back via `station dump`) | The dynamic actuator for C5 | Upstream host blocked |
| **hostapd airtime policy** [V via mirror] | not verified | `airtime_mode` 0–3, `airtime_sta_weight`, `airtime_bss_weight/limit`, `airtime_update_interval` | Static per-SSID split (work vs guest) and a known safe fallback (K10) | Needs a reload; use iw for dynamic changes |
| **OpenWrt 25.12.6 wifi-scripts** [V] | GPL-2.0; kernel 6.12.112 | UCI `airtime_*` options; wireless config validated against **JSON Schema** | Pin exact versions (O7); in-platform precedent for schema-validated policy (C6/K10) | — |
| **mt76** [V] | BSD-3; commit 2026-10-28 | MediaTek driver with AIRTIME_FAIRNESS + AQL | Real target hardware (C3); airtime-per-byte as a Wi-Fi capacity signal (C2) | — |
| **prplMesh** [V] | BSD-2-Patent; GitLab, 2026-10-26 | Open EasyMesh controller/agent; Service Prioritization rules; SCS/MSCS QoS management; **`dummy` backend runs without radios** | Mesh-wide QoS rules (C3/C5); emulation-friendly (K8/C6); MCV/prpl vocabulary (O6) | Heavy build; use GitLab, not the frozen GitHub mirror |
| **RDK OneWifi** [V] / **unified-wifi-mesh** [V] | Apache-2.0; v8.7_p1b / v0.3.1 | RDK-B Wi-Fi manager (TR-181 over RBus, steering, "Blaster" throughput) / RDK EasyMesh | Show your Wi-Fi module as an RBus plugin in production (O6) and nl80211 in the prototype | — |
| **usteer** [V] / **DAWN** [V] | GPL-2.0 | Band/AP steering with ubus `get_config`/`set_config` / 11k/v steering | Steering as a bounded, snapshot/restore remediation (C3/K10); verify via client info (C4) | Client-specific behaviour; some clients ignore 11v [S] |
| **Kismet** [V] / **horst** [V] | GPL-2.0 | Passive Wi-Fi survey / channel-utilisation view | Independent radio-side evidence (C4/O3), headers only (K1) | Needs a monitor-mode radio |
| **Mininet-WiFi + wmediumd** | see D | | | |

### H. Gateway platforms, TR-181/TR-369 and management (the judges' world)

| Tool | Licence · latest | What it is | How it helps CS3 | Caveats |
|---|---|---|---|---|
| **OpenWrt** [V] | GPL-2.0; v25.12.6 | Reference gateway OS (kernel 6.12.112, hostapd 2025-08-26, mt76 2026-03-19) | Pin in O7; target for the real-router demo | — |
| **prplOS** [V] | multi; 2026-10-29 | Carrier OpenWrt with Ambiorix TR-181; ships qosify; CI tests such as `046-qos-classification.t` add a `QoS.Classification`, check the iptables mark, delete it, and check it's gone | Ready pattern for **reversibility tests** (K4/K10) and TR-181 alignment (O6) | — |
| **prpl tr181-qos** (`mod-qos-tc`) [V] | BSD-2-Patent; 2026-10-13 | Device.QoS → Linux tc backend; supports Classification (subset), Queue, QueueStats, Shaper, Scheduler | **Model your policy objects on these paths** (O2/O6/K2) | App/Flow/Policer not implemented |
| **TR-181 data model** [V] | BSD-3; v2.21.0 (Amd 21, 2026-06-01) | `Device.QoS.Classification/App/Flow/Policer/Queue/QueueStats/Shaper/Scheduler`; `QueueStats.QueueOccupancyPackets/Percentage` (O3 queue depth); `Classification.StopProcessing` (new); `DropAlgorithm ∈ {RED, DT, WRED, BLUE}`, `SchedulerAlgorithm ∈ {WFQ, WRR, SP}`; `Device.WiFi.DataElements…STA.EstMACDataRateDownlink`; `Device.IP.Diagnostics.IPLayerCapacity()` | Standard vocabulary for the policy, dashboard and capacity estimate; **gap: no CAKE/FQ-CoDel/L4S, no airtime weight → propose `X_` extensions** (O9) | — |
| **OB-USP-Agent (obuspa)** [V] | BSD-3; v11.0.7 | Reference TR-369 agent; USP Services over authenticated UDS; `IPLayerCapacity()` runs udpst | Intent as a USP Set/Operate (O5); TR-471 capacity (C2); permissioned UDS (K9) | Device.QoS not built in; you register a USP Service |
| **Oktopus** [V] / **GenieACS** [V] | Apache-2.0 / AGPL-3.0; v1.24.6 / v1.2.16 | Open USP+CWMP controller / TR-069 ACS | Open "cloud → CPE" path for the operator tier (O6) | AGPL if hosted (GenieACS) |
| **OpenSync** [V] | BSD-3-style; V_7.4.1.0 | Plume CPE framework: `qosm`, `Interface_QoS`/`Interface_Queue`/`Linux_Queue`, **`AdaptiveQoS` (cake-autorate backend)**, FSM DPI plugins | Industrial baseline for C7; precedent architecture (O6) | CAKE required for adaptive QoS [S]; keep FSM to headers/SNI only (K1) |
| **OpenWISP** controller/monitoring [V] | GPL-3.0; 1.3.2 / 1.3.0 | OpenWrt fleet config; checks `ping`, `iperf3`, `wifi_clients`, `config_applied` | The open-source analogue of iCX (O3/O6); before/after checks (C4); observable rollout state (K10) | Heavy Django stack; not USP-native |
| **RdkWanManager** [V] | Apache-2.0 | RDK-B WAN manager | Cite for the RDK-B WAN side (O6) | — |

### I. Intent, policy-as-code and rollback (C5, K4, K10, C6)

| Tool | Licence · latest | How it helps CS3 | Caveats |
|---|---|---|---|
| **rpcd `uci apply/confirm/rollback`** + LuCI [V] | ISC / Apache-2.0 | **Native commit-confirmed**: `ubus call uci apply '{"rollback":true,"timeout":30}'` → measure → `ubus call uci confirm`, otherwise auto-revert (K4/K10) | Session-scoped ACLs |
| **netplan try** [V] | GPL-3.0; 1.2.2 | Same pattern on Ubuntu hosts (120 s auto-revert) | Host network config only |
| **Open Policy Agent** [V] | Apache-2.0; v1.22.0 | Rego guardrails before apply: boost TTL ≤ 2 h, min share ≥ 5%, ≤ 3 changes / 10 min, rate ≤ 95% of estimate (K4/K10/C5) | Run on the edge tier; use a tiny checker on the router |
| **CUE** [V] | Apache-2.0; v0.17.1 | Typed policy schema, e.g. `weight: >=1 & <=1024`; exports JSON Schema (C6/O7) | JSON Schema is the lighter option |
| **ONOS intent framework** [V] | Apache-2.0; dormant since 2022 | Cite the intent lifecycle (submit → compile → install → monitor → withdraw) for C5 design | Don't depend on it |
| **Home Assistant + ubus integrations** [S] | not verified | A "Work-call boost" button calling `qosify add` (O5 demo) | Built-in ubus tracker reportedly deprecated |

### J. Dashboards and telemetry (O3, E3, E5)

| Tool | Licence · latest | How it helps CS3 | Caveats |
|---|---|---|---|
| **cake-stats** [V] | MIT; v1.0.30 | Parses every CAKE per-tin field (delays, backlog, drops, marks, flows) every 100 ms; `/api/stats`, `/api/history`, SSE `/events`. **Direct O3 queue-depth source** | A web UI, not a Prometheus exporter, so write a small `tc -j -s qdisc` exporter for Grafana (see `08`) |
| **node_exporter** [V] | Apache-2.0; v1.12.1 | `qdisc` collector + CPU (E5) | No per-tin CAKE fields |
| **tc_exporter** [V] | MIT; v0.9.0-rc1 | netlink tc stats, **multi-netns** (fits the testbed) | No CAKE collector |
| **prometheus-node-exporter-lua** [V] | Apache-2.0; 2026.06.05 | OpenWrt collectors (`wifi_stations`, `hostapd_stations`, `nft_counters`, `textfile`) | **No airtime/AQL metric**: add a textfile collector over debugfs, giving a Jain-over-airtime panel (E3) |
| **Grafana** [V] / **Telegraf** [V] / **collectd** [V] | AGPL-3.0 / MIT / MIT | Dashboard / agents (collectd = luci-statistics backend) | Grafana is AGPL: run unmodified, or build a small UI |

### K. Secrets and licences (K9, K6)

| Tool | Licence · latest | Use |
|---|---|---|
| **gitleaks** [V] | MIT; v8.30.1 | Pre-commit + CI secret scan; keep the report as K9 evidence |
| **sops** [V] | MPL-2.0; v3.13.3 | Encrypted USP/MQTT credentials in the repo |
| **git-secrets** [V] | Apache-2.0; 2019 | Fallback hook |
| **REUSE** [V] | GPL-3.0+; v6.2.0 | SPDX headers + `reuse lint` CI gate, which produces the K6 table |
| **licensee** [V] / **scancode-toolkit** [V] | MIT / Apache-2.0; v10.1.0 / v32.5.0 | Detect dependency licences; full inventory/SBOM |

---

## 3. Online posts and papers: the useful insight in each

| Source | Insight | Clauses |
|---|---|---|
| OpenWrt forum "CAKE w/ Adaptive Bandwidth" (threads 108848 → 191049) [S] | Static CAKE is either wasteful or bloated when capacity varies. WAN reflectors can't see LAN Wi-Fi bufferbloat. Users loosen the "aggressive" defaults | C2 E4 O9; LagLens rationale |
| wanctl post-mortem README [V] | Actuator latency matters (REST ≈ 50 ms vs SSH 150–200 ms). Evening cable congestion is ISP-side. cake-autorate matched or beat the custom controller (p50 0.2 ms / p95 9.1 ms / p99 20 ms added latency) | C7 honesty, E2, E4, O9 |
| OpenWrt forum "Qosify: new package" [S] | eBPF remarking runs before ingress CAKE, so download marking works. CAKE can't span CPUs (hence cake_mq). Users want marking without CAKE management | C1 C3 E5; separate classifier and enforcer (C6) |
| QoSmate README [V] | "Elevating too much traffic equates to no prioritisation" | C5 cap on concurrent boosts; K4 |
| LibreQoS StormGuard/TreeGuard/v3 docs [V] | dry_run first, floors, CSV decision log, restore on disable, last-known-good boot, a dedicated "Known limitations" page | K10 K4 O9 C4 |
| Gargoyle ACC forum posts [S] | Cut only under real load (>15% of link); proportional correction; capped ramp to avoid instability; MinRTT costs about 30% throughput | E4 K10 C5 |
| IETF draft-ietf-ippm-responsiveness-09 [V via GitHub source] | RPM formula; Low/Medium/High confidence from stability (MAD = 4 intervals of 5 s, SDT = 5%) | K5 C4 E1 |
| RRUL spec (bufferbloat.net) [S] | 4 up + 4 down TCP with diffserv marks + UDP/ICMP probes is *the* standard stimulus | O4 E2 |
| RFC 9946 UDPSTP / BBF TR-471 [S + V README] | Measure capacity with UDP and receiver feedback, not TCP speed tests | C2 E1 |
| ePPing papers (SNCNW'22, PAM'23, IETF 116 MAPRG) [S] | Header-only passive RTT at >1 Mpps per core; reporting volume is the overhead | K1 E5 C4 |
| "Piece of CAKE" (LANMAN 2018) [S] | Integrated shaper + AQM + fairness + diffserv beats piecemeal setups; open test data | C3 K7 O6 |
| OpenSync wiki "Latency optimisation under variable load" [S] | Adaptive shaping API with min/base/max per direction; CAKE required; cake-autorate tested "in a simulated FWA environment" | C2 C7 K8 |
| OpenWrt forum "AQL and the ath10k is lovely" [S] | AQL can undermine fairness; regressions around 21.02–22.03; no weights without the driver flag | C3 E3 E4 O9 |
| OpenWrt forum "Lets talk about usteer" [S] | Client-specific steering; some clients ignore 11v. Remediation must verify its effect | K10 C4 |
| BBF QED / TR-452 Quality Attenuation (ΔQ) [S] | Report latency percentiles and decompose them; speak the BBF language | C4 O3 E2 |
| Comcast LLD/L4S trials [S] | About 10 ms working latency for marked traffic "without adversely impacting unmarked". Respect ECT(1)/DSCP 45; don't re-mark it | E2 E3 O9 |
| "Sweet Danger of Sugar" (SIGCOMM 2025) [S] | BERT-style traffic models rely on shortcuts; "a simple shallow baseline beats all" | C7 E1 K7 |
| "When Simple Model Just Works" (2025) [S] | k-NN on sizes/timing/direction matches deep models; deduplicate before splitting | C7 E1 |
| Drift benchmark on CESNET-TLS-Year22 (2025) [S] | Classifiers degrade soon after deployment, so a correction loop is mandatory | K5 E4 O9 |
| RFC 9849 ECH + Cloudflare ECH default [S] | SNI is disappearing behind CDN outer names; don't build on it; report an "ECH-ready" ablation | K1 C1 O9 |
| IPFire community CPU post [S] | CAKE about 190 Mbit/s vs fq_codel 650 Mbit/s on a Celeron | E5 |

---

## 4. Creative combinations (merged across the four tracks, aligned to LagLens)

1. **Commit-confirmed, TR-181-native QoS loop** (K4 K10 C4 E4 O6)
   - Every policy is a TR-181 `Device.QoS` diff (prpl tr181-qos shapes), plus an `X_TELIPORT_AirtimeWeight` extension.
   - Validate it with guardrails (OPA or a tiny checker).
   - Apply it via `uci apply {"rollback":true,"timeout":30}` or a `tc -batch` transaction with last-known-good.
   - Verify with QueueStats occupancy, ePPing RTT, an irtt "call" probe and `iw station dump` airtime.
   - Call `confirm` only if p95 latency and jitter improved and every class kept its floor; otherwise the timer rolls back. Every attempt is logged.
   - This is the self-healing / fewer-truck-rolls story behind iCX.
2. **Two-hop adaptive QoS: WAN CAKE + Wi-Fi airtime** (C2 C3 C7 E1, the LagLens core)
   - **Capacity:**
     - WAN: cake-autorate-style delay control, calibrated with TR-471 `IPLayerCapacity()` via obuspa + udpst.
     - Wi-Fi: DataElements `EstMACDataRateDownlink` plus mac80211 airtime accounting.
   - **Locate the bottleneck:** ePPing split RTT.
   - **Act:** CAKE rate/tins vs `iw … airtime_weight`.
   - **Compare:**
     - static sqm;
     - OpenSync-style cake-autorate (the industry baseline);
     - your attribution model choosing *which hop to fix*.
   - Run it in Mininet-WiFi (labelled emulation) and on one mt76 router.
3. **Self-expiring "work-call boost" over USP** (C5 O5 K3 K4 K9)
   - A UI or Home Assistant button sends USP `Operate` (Oktopus → obuspa → your USP Service), which runs `qosify add {ipv4, ipv6, dscp, "timeout":3600}` plus a raised airtime weight.
   - Both expire in the kernel or hostapd even if the controller dies.
   - A guardrail caps concurrent boosts (QoSmate's warning).
   - Credentials are kept in sops, and gitleaks runs in CI.
4. **Conformal glass-box classifier with a privacy ladder** (C1 K1 K5 C7 E1 K6)
   - **Privacy ladder:** Level 0 = sizes, timing, direction (nfstream with nDPI off). Level 1 = +JA4 (BSD)/ALPN, opt-in. Level 2 = nDPI/Zeek as an offline lab oracle only.
   - **Model:** LightGBM → Treelite/emlearn (E5), wrapped in MAPIE/crepes.
   - **Abstain path:** sets spanning more than one tier abstain to Best-Effort and ask the user. Answers become TTL overrides plus labels, audited by cleanlab and chosen by modAL.
   - **Report:** accuracy per privacy level and an "ECH-ready" ablation. Baseline = nDPI confidence + dscpclassify-style rules.
5. **Capacity oracle scoring rig** (C2 C7 E1 E4 K7)
   - Convert Mahimahi/Pantheon traces, plus the 100→20 Mbps step, into a timed `tc change` schedule (dual-stack, your CAKE stays in path), with the ground-truth rate known at every moment.
   - Score cake-autorate vs BOCPD/river change-point estimators (the BOCPD run-length posterior doubles as a K5 confidence).
   - Metrics: MAE, time-to-detect, overshoot, oscillation count.
6. **Triple-evidence QoE verifier with RPM-style confidence** (C4 K5 K10)
   - Three kinds of evidence:
     - Active: irtt EF probe, IPv4 and IPv6.
     - Passive: ePPing per device.
     - App: aiortc/WebRTC getStats, dash.js stalls.
   - Each metric gets an IETF-RPM-style stability label (Low/Medium/High).
   - Roll back automatically when a high-confidence verdict is worse than the baseline.
7. **Measured choice of qdisc** (C7 O4 E2 E5)
   - Run the same scenarios on fq_codel, piece_of_cake, layer_cake+DSCP, HFSC hybrid and DualPI2+udp_prague.
   - Report latency, jitter, loss, Jain's index and CPU. Judges then see why you picked CAKE, rather than being told.
8. **Safe slow-loop tuning** (C7 K4 K10)
   - SafeOpt or Ax tunes shaper headroom and tin shares, with hard constraints "bulk ≥ 10%" and "p95 voice ≤ X".
   - Trial in ns3-gym first (labelled simulation), then promote via the commit-confirmed loop (combination 1).

---

## 5. Licence quick-reference (K6)

| Licence group | Tools | How to handle |
|---|---|---|
| **GPL-2.0** | kernel qdiscs, sqm-scripts, qosify, cake-autorate, irtt, ePPing, ns-3, dscpclassify, Suricata, usteer, DAWN, Kismet | Run as separate processes, or publish your changes |
| **GPL-3.0** | flent, Mahimahi, ntopng, QoSmate, routerperf, FreshTomato, Argus, OpenWISP, netplan | Same as GPL-2.0 |
| **AGPL-3.0** | Grafana, GenieACS, Firewalla | Run unmodified, or avoid if offered as a hosted service |
| **LGPL-3.0** | nDPI, nfstream, LibreSpeed | Dynamic linking is OK |
| **MPL-2.0** | sqm-autorate, sops | — |
| **Restricted** | JA4+ (FoxIO non-commercial, patent pending), MIRAGE dataset (CC BY-NC-ND) | Only plain JA4 is BSD; MIRAGE allows no derivatives |
| **No licence file (no reuse grant)** | cake-qos-simple, YaTC, NetMamba, TrafficLLM, Pantheon, Puffer, tievolu/sqm-autorate, Asus-cake-autorate | Ideas and data only, with attribution |
| **Avoid** | Ostinato (repo emptied), nft-qos (dropped from 25.12) | — |
| **Permissive** | MIT / BSD / Apache: most of the rest | Use freely |

---

## 6. Gaps and unverified items

- Whether `mac80211_hwsim` honours airtime weights/AQL. **Verify in Round-2 week 1**; if not, demo airtime only on a real mt76 router and say so (O9).
- Upstream iw/hostapd licence and version (kernel.org and w1.fi blocked; read via mirrors).
- `cake_mq` kernel version (7.0) and DualPI2 from 6.17: taken from search results and READMEs, not release notes.
- Tag *release* dates (mostly commit dates were visible).
- Not verified at all: D-ITG licence; IPFire licence version; pfSense CE current version (sources conflict); CESNET/ISCX/CIC dataset licences; Tranalyzer2 licence.
- Two names sometimes cited do not seem to exist: `sqm-autorate-nss` and `autorate-ingress` [S].
- Content of forum, IETF and bufferbloat pages is [S] (hosts blocked).
