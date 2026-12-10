# 10 · Round 2: what changed, new ideas, and a 9-day build plan

> **History note (10 Dec 2026):** this is an early research note. Weekday labels are corrected to the December 2026 calendar (Thu 10, Fri 11, Sat 12, Sun 13). The day-by-day plan in §4 is superseded by `docs/03_BUILD_PLAN.md`. The "submit by 18:00 / portal closes 23:59" figures come from an unclear source and are **UNVERIFIED**; Uma must confirm the official deadline.
*Written 4 Dec 2026. Round 2 runs **20 Nov 2026, 22:00 to 13 Dec 2026, 23:59 IST** (portal screenshot). The deliverables are a **10-slide PPT**, a **3-minute video**, and a prototype or other supporting multimedia "if any". Shortlisted teams who submit become eligible for PPOs/PPIs.*

Source tags: **[S]** = from search results or summaries (page not opened directly; some sites are blocked from this container); **[K]** = background knowledge, check before relying on it; **[V]** = verified here. Dates are as reported by the sources.

## 0. Where we stand

- **Done:** the Round-1 one-slider (`submission/Freaks_CS3_LagLens_Round1_final.pdf`), research docs 01–09, `research/tools/split_rtt.py` (passive split RTT, tested on a synthetic pcap), and `submission/evidence/testbed.sh` (netns home testbed; plumbing validated, CAKE arm not yet run).
- **Not done:** any LagLens code (controller, classifier, locator, dashboard), any measured numbers, any hardware purchase.
- **Changes from the earlier plan (`submission/07_round2_plan.md`):**
  - That plan assumed four weeks; **9 days remain**.
  - The video is **3 minutes**, not 5.
  - The prototype is optional ("if any"), but it is the strongest evidence we can show.

  So scope is cut to a **lab-first MVP** that works with no new hardware (§3). Real-home and Wi-Fi pieces are add-ons.

## 1. What's new and useful (2026, newest first where known)

Very little *major* happened in exactly the last 30 days. The items marked **(30 d)** fall in that window; the rest are 2026 developments we hadn't used yet.

| # | Finding | Date | Why it helps LagLens | Action |
|---|---|---|---|---|
| 1 | **India 5G FWA:** Jio about 9.61 M and Airtel about 4.11 M 5G fixed-wireless subscribers (October 2026 TRAI data) [S] | Published about 3 Dec 2026 **(30 d)** | Cellular is already *home broadband* for about 13.7 M Indian homes (Jio/Airtel AirFiber). Our Jio + Airtel SIM WANs are realistic, and FWA capacity varies constantly, which is exactly where adaptive QoS matters | Slide 2 (problem) and slide 9 (impact). Pitch an "FWA mode" (§2-B) |
| 2 | **cake-autorate status:** in October 2026 the maintainer said a release is overdue and recommended running master; 3.2.1 is the last stable release. Forks are active: JMarty v3.5.0 with a LuCI app, "Cake-Autorate-Reborn" (C rewrite, Feb 2026), and a Go/RouterOS fork for LTE with a commit on 10 Nov 2026 [S] | Oct–Nov 2026 **(30 d)** | Our deterministic baseline is still the reference, and is still written for variable LTE/5G links | **Pin a commit** of lynxthecat master (or 3.2.1) for the baseline arm; cite the fork activity as "the community still lacks a cross-layer answer" |
| 3 | **Tata Elxsi "Smart Executor"** (AI-powered experience assurance), shown at the RDK Global Summit 2026 in Amsterdam on 14 Sep 2026 [S]. It measures real subscriber experience for streaming, gaming, video calls and VPN. Testers type scenarios in plain language and AI agents run them on real devices (Teams/Zoom/WhatsApp, Wi-Fi calling) [S, LinkedIn] | Sep 2026 | **This is our judges' own direction.** Smart Executor *measures* experience. LagLens *acts on the gateway* to fix it and then re-measures. Same activity list as ours (calls, gaming, streaming) | Position: "measure → locate → fix → verify on the gateway". Never claim integration; say "complements experience-assurance tools such as Smart Executor" |
| 4 | **Tata Elxsi + RDK-B on Qualcomm 5G FWA** (world-first integration, 2024) [S]. Tata Elxsi also offers a platform for deploying third-party services on home gateways [S] | 2024 (context) | Links finding #1 to Tata Elxsi's business: RDK-B on FWA gateways is a product line they already run | Production slide: "RDK-B FWA gateway → LagLens as a gateway service" |
| 5 | **TR-369 USP 1.5** (Jan 2026); **OBUSPA integrated in prplWare and RDK-B** (BBF, 19 Feb 2026); **prpl LCM** manages OCI/LXC containers via TR-181 SoftwareModules over USP, with an RDK-B reference integration contributed by Consult Red [S] | Jan–Feb 2026 | Gives a concrete operator-deployment story: LagLens ships as an **LCM-managed container app**, configured via a TR-181 vendor extension over USP | One slide on the operator path; no build needed |
| 6 | **BLADE** (NSDI 2026, Tencent/PKU et al.): the Wi-Fi last-mile AP is the *primary* latency bottleneck for real-time apps. Adaptive contention-window control cut Wi-Fi tail latency more than 5× under heavy contention and cut cloud-gaming video stalls by more than 90% [S] | Mar 2026 | Strong 2026 evidence for our core claim that lag often lives in Wi-Fi, not the line. It also shows the size of the prize | Cite next to the 41-of-47-homes study. Don't build it: it needs every transmitter changed |
| 7 | **Wi-Fi fault-diagnosis benchmark** (arXiv 2605.22008): campus testbed, automated injection of **11 Wi-Fi fault conditions**, more than 10k samples. Existing methods struggle with heterogeneous cross-layer data. It also has an LLM-reasoning evaluation [S] | May 2026 | A fault taxonomy and method for evaluating our **locator**; possibly data | Borrow the injection method and the relevant fault types for our locator test. Check dataset licence and availability before use |
| 8 | **Deterministic reliability scoring for 802.11 diagnosis** (arXiv 2606.06871) and **"SoK: semantic decision engines in network control loops"** (arXiv 2610.06425, Oct 2026). A smart-home agent paper (2610.04923) deliberately **withholds network/OS config access** from the LLM [S] | Jun–Oct 2026 | Supports our design rules: confidence + abstain; AI never touches the fast loop; guardrails and rollback | Cite on the "safe AI" slide. Our LLM (if used) only *explains*, never configures |
| 9 | **cake_mq** (multi-queue CAKE) merged for Linux 7.0 and backported to OpenWrt 25.12. Releases carry a known-issue note that "throughput may be unexpectedly low on some configurations" [S] | 2026 | Not needed at our rates (≤ a few hundred Mbps) | Keep **single-queue `cake`**; mention cake_mq as the multi-gigabit path |
| 10 | **OpenWrt 25.12.x:** `apk` replaced `opkg`. 25.12.2 fixed a **2.4 GHz Wi-Fi latency regression of up to several seconds** introduced in 25.12.1. Latest listed is 25.12.6 (18 Oct 2026) [S] | Mar–Oct 2026 | Avoid a firmware bug that would ruin a Wi-Fi demo | Use **≥ 25.12.2** (prefer 25.12.6); commands use `apk add` |
| 11 | **cake-stats** (galpt): a lightweight real-time web UI for CAKE statistics, run by its author on a **GL.iNet Flint 2**; v1.0.3 fixed TX stats on cake_mq [S] | 2026 | A ready dashboard piece for per-tin graphs on the exact router we planned | Reuse or take ideas (check licence); our dashboard adds the decision timeline |
| 12 | **Responsiveness (RPM)**, IETF IPPM draft (-09): RPM = round trips per minute under working conditions. 300 RPM is poor (about 200 ms), 1000 fair (about 60 ms), 6000 good (about 10 ms). Linux client: `goresponsiveness`; it can self-host the server (just a web server) [S] | 2025–26 | One **headline number non-experts understand**, and the same idea as Apple's `networkQuality` | Report "RPM before → after" in the video and on slide 8, alongside p95 added latency |
| 13 | **nDPI 6.0** (Aug 2026) changed its **licensing terms** (for-profit vs not-for-profit use) [S] | Aug 2026 | Licence risk if nDPI ends up in the product path | Keep nDPI/nfstream **offline, for labelling only** (as planned); note it in the licence table |
| 14 | **LibreQoS 2.0** (Mar 2026): ISP-side CAKE platform with passive RTT and retransmit monitoring [S] | Mar 2026 | Shows operators value passive RTT. LibreQoS manages the ISP edge; LagLens manages the home | One line in "related work" |
| 15 | **mt7996 Wi-Fi 7 / MLO** on OpenWrt still depends largely on the vendor SDK, with throughput complaints on mainline [S] | 2026 | Not worth the risk in 9 days | Stay on **Wi-Fi 6 mt76** (Flint 2 / AX23) |

## 2. New ideas, ranked by demo value per day of effort

| Rank | Idea | What the judge sees | Effort | Keep? |
|---|---|---|---|---|
| A | **"Lag Report" explainer.** Turn each decision-log entry into plain English: *"21:04 · Your Zoom call lagged (+180 ms). Cause: the laptop's download filled the Jio line's queue. Action: call moved to the Voice lane, download shaped. Result: +22 ms, kept after a 10 s check."* Template-based first. An *optional* small LLM only rephrases; it **never** changes settings (finding #8) | AI that is explainable, safe, and talks like Smart Executor's plain-language scenarios | 0.5–1 day | **Must** |
| B | **FWA / mobile-data mode.** The capacity estimator treats each SIM WAN as a variable link (delay-based, like cake-autorate, plus change-point detection). Optional: read cellular signal (RSRP/SINR) from the phone over ADB as an extra input [K]. The **second SIM steers bulk flows** when WAN-1 dips | A realistic Indian home (finding #1), live and unscripted | 1 day (signal input optional) | **Must** (estimator), **Should** (SIM steering) |
| C | **Closed loop on experience, not just ping.** Per-activity probes: irtt as the call proxy, a video-buffer proxy, and **RPM** (finding #12). "Verify" keeps a change only if the probe improves | Measure → fix → re-measure, the loop Smart Executor only half covers | 0.5 day | **Must** |
| D | **Locator fault bench.** Scripted injections: line bufferbloat, line rate drop, home uploader, Wi-Fi airtime hog (ESP32 in 11b), weak link (distance or attenuation). Score rules vs model by F1 and time to the right action (finding #7) | The "find WHERE" claim backed by numbers | 1 day (lab parts), more for Wi-Fi | **Should** |
| E | **Operator packaging story.** TR-181 vendor-extension object (`Device.X_LagLens.`…), USP commands (`Boost()`, `Rollback()`), shipped as a prpl LCM / RDK-B container (finding #5) | Thought through for production, in Tata Elxsi's own stack | 2 h (one slide + one YAML) | **Must** (slide only) |
| F | **"Boost my call for 60 min" intent** from the dashboard, with a countdown and auto-expiry | User control and safety at once | 0.5 day | **Should** |
| — | BLADE-style contention-window tuning, Wi-Fi 7 MLO, full bonding, large-scale ML training | — | Too large or too risky for 9 days | **Drop** (mention as future work) |

## 3. MVP scope for 13 Dec

**Must (lab, no new hardware):**
1. **Lab:** `testbed.sh` grown into YAML scenarios.
   - **S1** ISO download + call.
   - **S2** line drops 100→20 Mbps.
   - **S3** home uploader.
   - Optional **S4** two WANs (WAN-1 dips, bulk moves to WAN-2).
   - Seeds, ≥ 5 runs per arm.
2. **Baselines:** no QoS · static CAKE + port rules · cake-autorate (pinned commit).
3. **LagLens daemon v0 (Python):**
   - **Collector:** split RTT per device from `split_rtt.py` logic, `tc -s qdisc` tin stats, irtt.
   - **Classifier:** rules first; LightGBM + abstain if time allows.
   - **Locator:** rules on split RTT plus queue stats.
   - **Policy:** nft DSCP marks → CAKE diffserv4; rate setter.
   - **Verify:** health check → keep or roll back; a watchdog falls back to static CAKE.
4. **Dashboard:** latency per device, tins, the decision timeline and the Lag Report (A). Grafana, or a single-page Flask/FastAPI app.
5. **Results:** a table per scenario × arm (p95 added latency, jitter, goodput, settle time, RPM). It must include a "results that don't favour us" row.

**Should (if hardware arrives):** a real home run with the Jio + Airtel phones tethered into the Linux VM (USB tethering works with no router purchase), and Wi-Fi airtime weights on an OpenWrt mt76 AP (Flint 2 or AX23).
- **Cheap Wi-Fi fallback:** a USB mt76 Wi-Fi adapter on the Linux VM running hostapd in AP mode. Airtime fairness and AQL support depend on the driver, so check before relying on it [K].

**Could:** LLM rephrasing for the Lag Report; ESP32 airtime-hog demo; RPM server self-hosted.

## 4. Day-by-day plan (4–13 Dec)

| Day | Uma (network and safety) | Chenna Kesav (ML and data) | Exit check |
|---|---|---|---|
| **Fri 4 Dec** | Ubuntu VM in UTM: `sch_cake`, `netem`, `ifb` load (`modprobe`). Run `testbed.sh` none vs cake | Repo skeleton `laglens/` (collector, locator, policy, verify, api); metrics store (SQLite) | First EMULATED bufferbloat numbers (none vs static CAKE) |
| **Sat 5** | Policy enforcer: nft DSCP marks + CAKE diffserv4 + IFB ingress; rollback (save/restore qdisc + nft) | Collector: live split RTT per device, tc tin stats, irtt probe → SQLite | Daemon marks a call flow and the call's tin delay drops in S1 |
| **Sun 6** | Verify loop + watchdog; intent "Boost 60 min" | Capacity estimator (delay-based + change-point) vs pinned cake-autorate in S2 | S2 settle-time numbers for both |
| **Mon 7** | Scenarios S3 (uploader) and S4 (two WANs, per-flow `ip rule`) | Locator v0 (rules) + fault bench; Lag Report templates | Locator names the right source in S1–S3 |
| **Tue 8** | Real home: phones tethered to the VM as WAN-1/WAN-2; short real-SIM runs (watch data caps) | Flow capture → features → LightGBM + calibrated abstain; compare with rules | Classifier macro-F1 + abstain rate on held-out sessions |
| **Wed 9** | Wi-Fi (only if an AP is available): airtime weight check + airtime-hog demo | Dashboard: timeline, tins, per-device latency, Lag Report, RPM | End-to-end demo runs in one click |
| **Thu 10** | Full matrix: scenarios × arms × 5 seeds (scripted, overnight) | Results tables + charts; "doesn't favour us" section | **Code freeze 22:00** (historical; the current freeze is Sat 12 Dec 18:00, `docs/03`) |
| **Fri 11** | Deck slides 1–5 | Deck slides 6–10 | Deck v1 |
| **Sat 12** | Record the demo screen capture | Video edit to **3:00** + voice-over | Video v1 |
| **Sun 13** | Final review, PDF export, **submit by 18:00 IST** (portal closes 23:59) | Push repo, README with exact versions + licence table | Confirmation screenshot |

## 5. Ten-slide outline (Round 2)

1. **Title + one-line claim:** "LagLens finds where lag lives and fixes it at the source".
2. **Problem:** mixed home traffic; Wi-Fi is often the bottleneck (41/47 homes; BLADE 2026). 13.7 M Indian 5G-FWA homes on variable links.
3. **Insight + what's new:** best open QoS manages the line only. LagLens locates (line / Wi-Fi / device / uploader) → acts at that layer → verifies.
4. **Architecture:** devices → gateway (collector, classifier, locator, policy, verify) → WAN-1/WAN-2 (Jio/Airtel SIM). Dashboard + intent.
5. **How each layer acts:** CAKE diffserv4 + IFB, Wi-Fi airtime/AQL, per-flow WAN choice. Guardrails: TTL, tin floors, rollback.
6. **AI that beats a baseline:** table of rules vs AI per decision, with **measured** results; abstain and correction loop; Lag Report.
7. **Prototype and testbed:** lab topology, scenarios S1–S4, real-SIM setup photo.
8. **Results:** p95 added latency, settle time, goodput, RPM per arm. Include where we did not win.
9. **Operator path and impact:** RDK-B / prplOS, TR-181 vendor extension over USP, LCM container; fits next to experience-assurance tools (e.g. Smart Executor); FWA homes.
10. **Limitations, roadmap, team + repo link.**

## 6. Three-minute video beats

| Time | Beat |
|---|---|
| 0:00–0:20 | The pain: a call freezes when a download starts (screen + audio) |
| 0:20–0:45 | Idea in one sentence + the 5-step loop graphic |
| 0:45–1:50 | **Live demo:** S1 without LagLens (latency spikes, low RPM) → enable LagLens → dashboard shows "Located: Jio line queue" → action → latency drops → Lag Report sentence. Then S2: the line drops and the estimator follows |
| 1:50–2:20 | Results table (5 seeds) + one honest limitation |
| 2:20–2:45 | Operator path (RDK-B/USP/LCM) + FWA relevance |
| 2:45–3:00 | Team, repo, close |

## 7. Do first (today)

1. In the UTM Ubuntu VM: `sudo modprobe sch_cake sch_netem ifb`, then `sudo DOWN=100mbit UP=20mbit BASE_DELAY=20ms ./submission/evidence/testbed.sh up` and run `none` vs `cake` (see `submission/evidence/README.md`). These are our first real EMULATED numbers.
2. Decide hardware *today*: whether the Flint 2 / AX23 / USB Wi-Fi adapter can arrive by **Tue 8 Dec**. If not, Wi-Fi stays a design + limitation, and the demo is lab + real SIM WANs.
3. Create the `laglens/` package skeleton and agree on the decision-log JSON format. Everything (dashboard, Lag Report, results) reads that log.

## Sources

- India 5G FWA, October 2026 TRAI data: [Voice&Data](https://www.voicendata.com/telecom/airtel-adds-more-mobile-users-than-jio-in-october-trai-12861547)
- cake-autorate status and forks:
  - [lynxthecat/cake-autorate #419](https://github.com/lynxthecat/cake-autorate/issues/419)
  - [JMarty fork v3.5.0](https://github.com/JMarty/cake-autorate/releases/tag/v3.5.0-owrt4)
  - [Cake-Autorate-Reborn](https://forum.openwrt.org/t/cake-autorate-reborn-a-lightweight-c-rewrite-with-luci-ui-integration-v1-0-1/246965)
  - [cake-autorate-ros](https://github.com/Main-TakeSoft/cake-autorate-ros)
- Tata Elxsi:
  - [RDK Global Summit 2026](https://www.tataelxsi.com/news-and-events/events/tata-elxsi-at-rdk-global-summit-2026)
  - [RDK-B on Qualcomm 5G FWA](https://www.thefastmode.com/technology-solutions/37436-tata-elxsi-integrates-rdk-b-software-with-qualcomms-5g-fwa-gen-3-platform)
- USP and prpl:
  - [USP releases](https://github.com/BroadbandForum/usp/releases)
  - [OBUSPA in prpl and RDK](https://www.broadband-forum.org/news/2026-02-19-obuspa-integrated-with-prpl-and-rdk)
  - [prpl LCM (Consult Red)](https://consult.red/insights/consult-red-contributes-to-prpl-lifecycle-management-lcm/)
  - [prpl app store concept](https://prplfoundation.org/prpl-foundation-enables-open-source-app-store-concept-for-residential-cpe-based-on-rdk-b-and-prplos/)
- Wi-Fi research:
  - [BLADE, NSDI 2026](https://www.usenix.org/conference/nsdi26/presentation/guo-fengqian) ([arXiv](https://arxiv.org/abs/2603.16119))
  - [Wi-Fi fault-diagnosis benchmark](https://arxiv.org/abs/2605.22008)
  - [Ensemble 802.11 diagnosis](https://arxiv.org/pdf/2606.06871)
- AI in network control loops:
  - [SoK: semantic decision engines](https://arxiv.org/pdf/2610.06425)
  - [Smart-home agent resilience](https://arxiv.org/html/2610.04923v1)
- CAKE and OpenWrt:
  - [cake_mq backport](https://forum.openwrt.org/t/cake-mq-backport-of-multi-core-capable-cake-implementation-to-25-12-branch/246349)
  - [cake_mq status](https://forum.mikrotik.com/t/cake-mq-multi-core-capable-cake/271853)
  - [OpenWrt 25.12.0 notes](https://openwrt.org/releases/25.12/notes-25.12.0)
  - [OpenWrt 25.12.2](https://forum.openwrt.org/t/openwrt-25-12-2-service-release/248287)
  - [OpenWrt (Wikipedia)](https://en.wikipedia.org/wiki/OpenWrt)
  - [cake-stats UI](https://forum.openwrt.org/t/i-built-a-real-time-web-ui-for-cake-sqm-stats/246960)
- Measurement tools:
  - [Responsiveness draft](https://datatracker.ietf.org/doc/html/draft-ietf-ippm-responsiveness)
  - [goresponsiveness](https://github.com/network-quality/goresponsiveness)
- nDPI and LibreQoS:
  - [nDPI 6.0](https://www.ntop.org/?p=46309)
  - [LibreQoS 2.0 (LWN)](https://lwn.net/Articles/1064669/)
- Wi-Fi 7 on BPI-R4: [status thread](https://forum.openwrt.org/t/banana-bpi-r4-wifi7-status/201051?page=80)
