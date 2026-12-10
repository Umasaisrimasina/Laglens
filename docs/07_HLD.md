# 07 · High-level design (HLD)

## 1. Context

LagLens runs on the **home gateway** (here: the PC; in production: an ISP gateway running RDK-B/prplOS/OpenWrt). It sits between the home devices and one or two internet connections. It is observed and steered through a local dashboard/API, and later by an operator through TR-369/USP.

## 2. Layers (brief: device, edge, network, data, analytics, UI)

```mermaid
flowchart LR
  subgraph Device["Device layer"]
    D1[Laptop: call] --- D2[Laptop: game] --- D3[Phone: video/download] --- D4[ESP32: IoT / slow Wi-Fi]
  end
  subgraph Network["Network layer"]
    AP[Wi-Fi AP: mt76 / ISP Wi-Fi] 
    W1[WAN-1: Jio fibre or SIM]
    W2[WAN-2: SIM, optional]
  end
  subgraph Edge["Edge: LagLens gateway (PC, Ubuntu VM on Windows)"]
    COL[Sense: collector] --> BR[Brain: estimator · classifier · locator]
    BR --> POL[Decide: policy + guardrails]
    POL --> ENF[Act: enforcer tc/CAKE · nft · iw · ip rule]
    ENF --> VER[Verify: keep / rollback / safe mode]
    VER --> POL
  end
  subgraph Data["Data layer"]
    LOG[(Decision log JSONL)]
    RES[(results/ runs + manifests)]
    MLD[(ml/data flows CSV)]
  end
  subgraph Analytics["Analytics layer"]
    EST[Line-speed estimation]
    CLF[LightGBM vs rules]
    LOC[Bottleneck attribution]
    REP[Lag Report + experiment reports]
  end
  subgraph UI["UI layer"]
    DASH[Dashboard: latency · jitter · loss · throughput · queue · fairness]
    API[Intent API: boost · correct · cancel]
  end
  Device --> AP --> Edge
  Edge --> W1 & W2
  Edge --> LOG --> DASH
  BR -.uses.- EST & CLF & LOC
  VER --> REP --> DASH
  API --> POL
  RES --> REP
```
For the slide-4 diagram (black/grey), draw the same six boxes left to right.

## 3. Components (reusable groups = specs)

| Group | Spec | Responsibility | Reused by |
|---|---|---|---|
| core (contracts, config, shell, validate, decision log) | 01 | Types, safe command execution, input validation, logging | everything |
| metrics | 01 | Percentiles, jitter, loss, Jain, settle time, RPM, MAPE | daemon, UI, analysis |
| net command builders | 01 | All tc/nft/iw/ip commands + their undo | enforcer, deploy, lab |
| parsers + collector | 02 | Turn tool output into a `Sample` | daemon, ML recorder, analysis |
| brain | 03 | Estimate line speed, classify flows, locate the bottleneck, explain | daemon, ML |
| act + daemon | 04 | Capabilities, policy, enforcement, verification, safe mode, loop | — |
| UI/API | 05 | Dashboard + intents (localhost primary; authenticated LAN with token, never public) | daemon, replay |
| experiments | 06 | One scenario runner for lab and home, matrix, demo, reports, client kit | — |
| ML | 07 | Data generation, training, AI-vs-baseline evaluation | classifier |
| deliverables | 08 | Setup guide, licences, diagram, deck content + charts (Uma designs the slides, D9) | — |

## 4. Deployment views

| View | Gateway | WANs | Wi-Fi | Level |
|---|---|---|---|---|
| **Lab (EMULATED)** | `ll-rtr` namespace (UTM VM or the PC's Ubuntu VM) | `isp` namespace (tbf + netem), ☆ `isp2` | none | ADDON |
| **Real home A** | PC: Ubuntu VM on Windows (bridged LAN NIC, USB-passthrough tether) | Phone SIM (USB tethering, passed to the VM) | ISP router's Wi-Fi | PARTIAL / ADDON |
| **Real home B** (conditional: adapter + verified, D2) | PC: Ubuntu VM | Jio fibre + phone SIM | borrowed mt76 AP or ALFA in the PC (only if available and verified, D3; else PARTIAL) | FULL / PARTIAL |
| **Production (described, not built)** | ISP gateway (RDK-B/prplOS) | ISP line (+ 5G backup) | gateway Wi-Fi via vendor HAL | FULL / PARTIAL; managed over TR-369/USP, packaged as an LCM container |

## 5. Main data flow (every second)
1. **Sense:** read counters, probes, qdisc stats, stations, conntrack.
2. **Estimate:** adjust the shaped rate per WAN direction.
3. **Understand:** classify flows and refresh nft marks.
4. **Locate:** produce a verdict.
5. **Decide:** emit actions (or none).
6. **Act:** apply them.
7. **Verify:** after 10 s, keep or roll back.
8. **Explain:** write the Lag Report.
9. **Log + UI:** append to the log; refresh the UI state.

## 6. Key design decisions
1. **Stdlib-only core.** Runs on any Linux gateway, with no dependency risk.
2. **Polling at 1 s.** Simple and predictable. CAKE handles packet-level speed; the controller only steers.
3. **JSONL decision log as the single source of truth** for the UI, the reports and the evidence.
4. **CAKE + IFB + ctinfo.** Upload is shaped on WAN egress, download on the IFB, and DSCP is restored from conntrack marks.
5. **nftables sets with timeouts for marks.** Changes are cheap, atomic, bounded and IPv4/IPv6.
6. **Capability levels.** The same code runs on every gateway type and degrades safely.
7. **Verify-or-rollback plus safe mode.** Every automated change is reversible (brief).
8. **AI only where it beats a rule.** Each AI part has a deterministic baseline and a metric.

## 7. Deployment constraint: VM gateway (D14)
The gateway is a VM, so real traffic control depends on the VM seeing the physical LAN NIC (bridged) and the WAN interface (USB passthrough of the tethered phone, or a second bridged NIC), with forwarding on and CAKE/IFB applied on those interfaces. The Windows host must not route, share or bridge them. The gate G1–G7 in `docs/01` §1 decides whether results may be called REAL HOME. If the gate fails, the blocker is reported to Uma before the install method is changed.

## 8. Dashboard exposure (D13)
Loopback by default; optional LAN bind on the LAN IP only with a bearer token; firewall accepts the port from the LAN interface only; never on a WAN interface (`docs/09` T1, `docs/02` §7).

