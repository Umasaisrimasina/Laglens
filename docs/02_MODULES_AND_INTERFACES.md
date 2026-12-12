# 02 · Modules and interfaces (the contract the code follows)

The brief asks for "independently testable modules" with "inputs, outputs, state transitions, failure handling and success conditions for each module". This file is that specification. The code must match it. If the code needs to differ, change this file in the same commit.

## 1. Code layout (built in phases P1–P4 by Kiro; reusable groups per `.kiro/steering/structure.md`)

```
laglens-build/
├── laglens/
│   ├── __init__.py · __main__.py      CLI entry: python -m laglens ...
│   ├── core/       contracts.py (§2, FIXED) · config.py (§3) · shell.py · validate.py · decisionlog.py (§4)
│   ├── parsers/    tc.py · ping.py · iw.py · conntrack.py · iperf3.py · irtt.py      (pure)
│   ├── metrics/    stats.py (percentiles, jitter, loss, Jain, settle time, RPM, MAPE)  (pure)
│   ├── net/        commands.py (every tc/nft/iw/ip command + undo, §6)               (pure)
│   ├── sense/      collector.py                     MONITOR
│   ├── brain/      estimator.py · classifier.py · locator.py · report.py   ESTIMATE / UNDERSTAND / LOCATE / EXPLAIN
│   ├── act/        probe.py · enforcer.py · policy.py · verify.py         PROBE / ADAPT / DECIDE / VERIFY
│   ├── daemon.py                                    the loop, signals, safe mode
│   └── ui/         server.py · index.html · style.css · app.js   (§7, style: docs/10)
├── scenarios/  runner.py · S1–S5.json · F.json   (one runner for lab and real home)
├── lab/        testbed.sh · run_matrix.sh · demo.sh · summarize.py
├── clients/    role scripts (sh + ps1) · esp32_slow_station/
├── ml/         generators/ · record_flows.py · train_classifier.py · evaluate.py · models/ · data/
├── analysis/   summarize_matrix.py · make_charts.py · anonymise.py
├── deploy/     pc_gateway_setup.sh · reset.sh · laglens.service
├── scripts/    test.sh
├── tests/      test_<module>.py (unittest, no root; Linux-only tests skipped elsewhere)
├── configs/    lab.json · home_pc.json (placeholders) · home_pc.local.json (git-ignored)
├── results/    run outputs (commit summaries, not pcaps)
└── SETUP.md · LICENSES.md (spec 08)
```
In §5 below, a module named like `collector.py` lives in the subpackage shown here (e.g. `laglens/sense/collector.py`).

## 2. Data contracts: `laglens/core/contracts.py` (copy exactly in spec 01, task 2)

```python
"""Shared data types for LagLens. FIXED interface: change only together with docs/02."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Level(str, Enum):
    FULL = "FULL"          # line + Wi-Fi airtime + path
    PARTIAL = "PARTIAL"    # line; Wi-Fi only via DSCP->WMM tags + advice
    ADDON = "ADDON"        # separate box between ISP router and home: line only
    DIAGNOSE = "DIAGNOSE"  # observe, locate, explain; no changes


class TrafficClass(str, Enum):
    VOICE = "voice"; GAME = "game"; VIDEO = "video"; BULK = "bulk"; BEST_EFFORT = "best_effort"


# DSCP code points per class (CAKE diffserv4: EF/CS4 -> Voice tin, AF41 -> Video, CS1 -> Bulk, CS0 -> Best Effort)
DSCP = {"voice": 46, "game": 32, "video": 34, "bulk": 8, "best_effort": 0}
DSCP_NAME = {46: "ef", 32: "cs4", 34: "af41", 8: "cs1", 0: "cs0"}
CTMARK_FLAG = 0x80        # ct mark low byte = DSCP | 0x80 (restored on ingress by tc ctinfo "dscp 63 128")
CTMARK_PATH2 = 0x200      # ct mark bit: route this connection via WAN-2
CAKE_TINS_DIFFSERV4 = ["Bulk", "Best Effort", "Video", "Voice"]  # order of "tins" in tc JSON


class VerdictKind(str, Enum):
    NONE = "NONE"
    LINE_DOWN = "LINE_DOWN"          # download direction of a WAN is the bottleneck (bufferbloat)
    LINE_UP = "LINE_UP"              # upload direction is the bottleneck
    HOME_UPLOADER = "HOME_UPLOADER"  # one LAN host's upload fills the uplink
    WIFI_STATION = "WIFI_STATION"    # Wi-Fi is the bottleneck; target = culprit station MAC
    ISP_PATH = "ISP_PATH"            # internet-side delay with low load: outside the home (report only)


class ActionKind(str, Enum):
    RATE_CUT = "rate_cut"      # lower shaped rate on one WAN direction
    HOST_BULK = "host_bulk"    # put one LAN host's traffic in the Bulk tin
    AIRTIME = "airtime"        # set a Wi-Fi station's airtime weight
    PATH = "path"              # send new connections of a host via WAN-2
    BOOST = "boost"            # user intent: a device's traffic -> Voice tin, with TTL
    MARK = "mark"              # classifier mark for one flow (continuous, not verified individually)


@dataclass
class Capabilities:
    level: Level
    cake: bool; ifb: bool; ctinfo: bool; nft: bool; conntrack: bool
    airtime: bool; aql: bool
    wifi_iface: str = ""
    notes: list[str] = field(default_factory=list)


@dataclass
class WanStats:
    name: str
    rx_bps: float              # bits/s received on the WAN (download)
    tx_bps: float              # bits/s sent on the WAN (upload)
    rtt_ms: Optional[float]    # probe RTT to the WAN's probe_target; None = lost
    loss: float = 0.0          # 0..1 over the last 10 probes


@dataclass
class DeviceStats:
    name: str
    ip: str
    rtt_ms: Optional[float]    # "home leg" RTT: gateway -> device
    loss: float = 0.0
    mac: str = ""


@dataclass
class Tin:
    name: str
    sent_bytes: int; backlog_bytes: int
    peak_delay_us: int; avg_delay_us: int; base_delay_us: int
    drops: int; ecn_mark: int
    sparse_flows: int = 0; bulk_flows: int = 0


@dataclass
class Station:
    mac: str
    signal_dbm: Optional[int]
    tx_bitrate_mbps: Optional[float]
    tx_packets: int; tx_retries: int; tx_failed: int
    tx_duration_us: Optional[int]      # cumulative airtime used for TX (if the driver reports it)
    airtime_weight: Optional[int]


@dataclass
class Flow:
    key: str                  # "udp|10.0.1.2|51820|142.250.82.10|19305"  (proto|lan_ip|lan_port|remote_ip|remote_port)
    proto: str                # "tcp" | "udp"
    family: int               # 4 | 6
    lan_ip: str; lan_port: int; remote_ip: str; remote_port: int
    kbps_up: float = 0.0; kbps_down: float = 0.0
    pps_up: float = 0.0; pps_down: float = 0.0
    size_up: float = 0.0; size_down: float = 0.0     # mean bytes/packet over the last interval
    duration_s: float = 0.0
    busy_frac: float = 0.0    # share of seen seconds with > 1 Mbps (burstiness)
    cls: Optional[str] = None
    confidence: float = 0.0
    abstained: bool = False
    corrected: bool = False   # class set by the user


@dataclass
class Sample:
    ts: float
    wans: dict[str, WanStats]
    devices: dict[str, DeviceStats]
    tins: dict[str, list[Tin]]        # key: interface (WAN egress or its IFB)
    stations: dict[str, Station]      # key: MAC; empty without Wi-Fi control
    flows: list[Flow]
    cpu_percent: float = 0.0          # LagLens process CPU (brief: CPU overhead)


@dataclass
class Verdict:
    kind: VerdictKind
    wan: str = ""
    target: str = ""                  # LAN IP (uploader) or station MAC (Wi-Fi culprit)
    confidence: float = 0.0           # 0..1
    metric_ms: float = 0.0            # the delay excess this verdict is about; Verify re-measures it
    evidence: dict = field(default_factory=dict)


@dataclass
class Action:
    id: str
    kind: ActionKind
    params: dict                      # what to apply
    undo: dict                        # how to revert exactly
    ttl_s: float = 0.0                # 0 = until verified/rolled back
    reason: str = ""
    verdict: Optional[Verdict] = None
    created_ts: float = 0.0


@dataclass
class VerifyResult:
    action_id: str
    outcome: str                      # "keep" | "rollback" | "expired"
    before_ms: float
    after_ms: float
    guard: str = ""                   # e.g. "bulk throughput fell below 50%"
```

## 3. Config (JSON): `configs/*.json`

```json
{
  "dry_run": false,
  "level_override": null,
  "interval_s": 1.0,
  "lan_iface": "r0",
  "lan_cidr4": "10.0.1.0/24",
  "lan_cidr6": "fd00:1::/64",
  "wans": [
    {"name": "wan1", "iface": "r1", "ifb": "ifb-r1", "down_kbit": 100000, "up_kbit": 20000,
     "shape_frac": 0.9, "min_frac": 0.1, "probe_target": "10.0.3.2", "gateway": "", "masquerade": false}
  ],
  "devices": [{"name": "call-laptop", "ip": "10.0.1.2", "mac": ""}],
  "wifi": {"iface": "", "ssh": "", "hog_weight": 64, "default_weight": 256, "protect_weight": 512},
  "classifier": {"mode": "rules", "model_path": "ml/models/flow_lgbm.txt", "abstain_below": 0.6},
  "estimator": {"enabled": true, "delay_thr_ms": 15, "load_thr": 0.75, "dec": 0.9, "inc": 1.03},
  "locator": {"internet_excess_ms": 20, "home_excess_ms": 15, "util": 0.8, "uploader_share": 0.6},
  "verify": {"after_s": 10, "improve_frac": 0.2, "ok_ms": 10, "bulk_guard_frac": 0.5, "max_rollbacks_5min": 3},
  "safety": {"max_boosts": 2, "boost_max_min": 60, "action_ttl_s": 120},
  "log_path": "results/live/decisions.jsonl",
  "dashboard": {"enabled": true, "host": "127.0.0.1", "port": 8080}
}
```
**Rules**
- `config.load(path)` validates required keys and types, and fills defaults.
- An unknown key → warning, not crash. Keys starting with `_` (e.g. `_comment`) are ignored silently.
- `dashboard.host` defaults to `127.0.0.1`. For authenticated LAN access (D13) set it to the gateway's **LAN IP** (never `0.0.0.0`, never the WAN address); a token is then mandatory. The daemon refuses to start a non-loopback dashboard without a token.
- `wifi.ssh` (e.g. `root@192.168.29.3`) means Wi-Fi commands run on a remote AP over SSH, with a key; never store passwords.

## 4. Decision log: JSON lines (`decisionlog.py`)

One event per line: `{"ts": <unix float>, "type": "<type>", ...}`. The dashboard, the Lag Report and the analysis all read this. Types:

| type | fields |
|---|---|
| `start` | `version, level, caps{…}, config_name` |
| `sample` | every 5 s: `wans{name:{rx_mbps,tx_mbps,rtt_ms,loss}}, queues{iface:{tin:avg_delay_ms}}, classes{voice:n,…}, cpu` |
| `rate` | `wan, dir("down"/"up"), old_kbit, new_kbit, reason` |
| `classify` | `flow, cls, confidence, abstained, method("rules"/"ml")` (only on first class or a change) |
| `verdict` | `kind, wan, target, confidence, metric_ms, evidence` (only on change) |
| `action` | `id, kind, params, ttl_s, reason` |
| `verify` | `action_id, outcome, before_ms, after_ms, guard, report` (← the Lag Report sentence); `estimator_cuts_in_window` (int) only when the estimator cut the other direction of the WAN during a pending RATE_CUT |
| `suppressed` | `kind, wan, dir, reason("estimator_cut_within_settle"), age_s, settle_s, estimator_cut_ts, metric_ms` (a policy line cut skipped because the estimator had just cut the same wan and direction; one per suppressed loop pass) |
| `intent` | `kind("boost"/"correct"/"cancel"), ip or flow, cls, minutes` |
| `safe_mode` | `reason` |
| `tick` | every 10 loops: `loops, level, rates{wan:{down,up}}, pending[action ids], live`, plus the last sample: `cpu` (% of one core), `wans{name:{rx_mbps,tx_mbps,rtt_ms,loss}}`, `queues{iface:{tin:avg_delay_ms}}`, `classes{cls:flow count}` (proof the loop runs; replay and the analysis read these) |
| `stop` | last event of every run: `reason("loops"/"seconds"/"signal SIGINT"/"errors"/"start failed"/"exception"), loops, code` |
| `guard_skipped` | `action_id, reason` (the bulk-starvation guard could not run: empty flow list; the action is then judged on latency only) |
| `error` | `where, message` |

Example: `fixtures/sample_decisions.jsonl`.

## 5. Module specifications

Each row = **Inputs → Outputs · States · Failure handling · Success condition (the test)**.

### 5.1 `shell.py`
- **Inputs:** a command as a list, `dry_run`, optional `netns`.
- **Outputs:**
  - `run()` returns stdout and records the command in `history`;
  - `read()` always executes (reads are safe, even in dry-run) and returns `""` on failure.
- **Failure:** 10 s timeout; non-zero exit → `ShellError` (for `run(check=True)`) and an `error` event.
- **Success:** in dry-run, `history` holds the exact commands and nothing is executed.

### 5.2 `config.py`
- **Inputs:** JSON path.
- **Outputs:** a `Config` object.
- **Failure:** missing required key → clear error message naming the key.
- **Success:** `configs/lab.json` and `configs/home_pc.json` load; a broken file gives a readable error.

### 5.3 `decisionlog.py`
- **Inputs:** events (dict).
- **Outputs:** appends to JSONL; keeps the last 500 events in memory; `since(ts)` returns newer events.
- **Failure:** disk error → keep in memory, emit a warning, don't crash the loop.
- **Success:** round-trip write/read of `fixtures/sample_decisions.jsonl`.

### 5.4 `collector.py`: MONITOR
- **Inputs:** config, shell. Sources:
  - `/sys/class/net/<if>/statistics/{rx,tx}_bytes` (via `cat`, works inside netns);
  - `ping -n -c 1 -W 1 [-I wan] <target>`;
  - `tc -s -j qdisc show dev <if>`;
  - `iw dev <wlan> station dump` (local or over SSH);
  - `conntrack -L -o extended` (needs `nf_conntrack_acct=1`);
  - own process CPU (`/proc/self/stat`).
- **Outputs:** a `Sample` each interval. Pure parser functions:
  - `parse_cake_json(text) -> list[Tin]` (only `kind=="cake"` qdiscs);
  - `parse_ping(text) -> float|None`;
  - `parse_iw_station_dump(text) -> dict[mac, Station]`;
  - `parse_conntrack(text) -> list[dict]`.
- **Flow rates:** the difference of counters between samples, keyed by `Flow.key`. "Up" = original direction from a LAN address. Only LAN-originated flows are kept.
- **States:** keeps previous counters and per-flow history (duration, busy seconds).
- **Failure:** any single source failing → that field is empty or `None`, plus one `error` event per minute at most. Pings run concurrently (thread pool) so a lost probe can't stall the loop.
- **Success:** parsers return the expected values for every file in `fixtures/` (see `fixtures/EXPECTED.md`). `sample()` with a fake shell yields correct rates.

### 5.5 `estimator.py`: ESTIMATE (baseline: cake-autorate)
- **Inputs per call:** `achieved_kbit` (measured throughput in that direction), `rtt_ms` (the WAN probe).
- **Output:** new shaped rate (kbit/s), clamped to `[min_frac, shape_frac] × line rate`. The cap `shape_frac × line` (0.9, the same rate as static CAKE) keeps headroom below the ISP's own buffer and keeps the comparison with static CAKE fair; it is not a new config knob. `min_frac <= shape_frac` is checked in config validation. The enforcer's own bounds stay `[floor, line]`.
- **Algorithm:**
  - **Baseline RTT:** moves down fast, `b = 0.5b + 0.5rtt` when rtt < b; up slowly, `b += 0.002(rtt − b)`.
  - **Rate rules** (`delta = rtt − b`, `load = achieved/rate`):
    - `delta > delay_thr` → `rate *= dec` (bufferbloat: cut);
    - `load > load_thr` and `delta ≤ delay_thr` for `inc_ticks` consecutive steps → `rate *= inc` (room: grow, bounded by the ceiling below);
    - low load → **hold**. There is no pull toward the base rate: without demand there is no evidence about capacity, and the old 10% drift toward the nominal 90% raised a rate that congestion had just lowered (VM validation, Issue 3).
  - **Capacity ceiling and bounded probing:** the controller remembers `ceiling`, the highest rate not yet seen to congest (unknown at start, so the first climb may reach the cap `shape_frac × line`). A congestion cut, a CUSUM snap or a kept policy cut sets `ceiling` to the lowered rate. Growth under load may exceed the ceiling by at most `probe_margin` (0.2), never above the cap, and only when no probe back-off is running. A probe that stays clean for `probe_confirm` (10) steps raises the ceiling to the probed rate (genuine capacity recovery is found this way, under load only, up to the cap). A probe that congests returns to the ceiling, ignores the next `SETTLE` (5) steps of queue drain for ceiling learning, and bars the next probe for `probe_wait × 2^(failures−1)` steps (`probe_wait` 30, capped at `probe_wait_max` 600). The ceiling does not decay by time: the capped back-off is the bound on how long a real recovery can go unnoticed (about `probe_wait_max` + ramp, under load; one step is `interval_s` = 1 s in `configs/lab.json`, so 600 steps = 10 min).
  - **Coordination with policy:** `notify_external(rate, congested)` is called by the daemon when the enforcer rate was moved by a policy cut (kept: lowers the ceiling) or a rollback (restores the rate, ceiling unchanged). A rate under verification is never moved by the estimator. In the other direction, the policy does not stack a line cut on an estimator cut: see 5.11 (`policy_settle_s`, default 5 s, wall-clock; equals the estimator's `SETTLE` (5 steps) only at `interval_s` 1 s, so scale it with `interval_s`. While the estimator keeps cutting, the policy stays suppressed until the rate reaches the floor). Under the shipped thresholds (`delay_thr_ms` 15 is below the locator's `internet_excess_ms` 20) the estimator normally absorbs congestion; the policy line cut acts only when the estimator has been quiet for `policy_settle_s`.
  - **Change-point:** CUSUM on `delta`. A sustained jump (e.g. the line dropped 100→20) → snap `rate = max(min, achieved × 0.9)` in one step. This is our addition beyond cake-autorate.
  - **Direction attribution:** the RTT probe is shared by both directions of a WAN. Delay (cut, CUSUM snap, probe loss) is only blamed on a direction with `load >= attr_load` (default 0.25, `estimator.attr_load`). An idle direction (e.g. upload carrying only ACKs during a download-only drop) holds and resets its CUSUM.
  - **Known limitation (shared RTT probe, loaded up+down):** attribution gates on load, not on which direction actually caused the delay, so it cannot separate congestion when both directions carry real demand at once. With `LOAD_DIR=both` a running download keeps the single shared RTT high, and because the upload is also loaded (`load >= attr_load`) every upward probe on the upload reads that high RTT as its own congestion. The VM run showed this on the UP line (EMULATED, SMOKE ONLY): config `up_kbit` 20000, `shape_frac` 0.9 gives base/cap `20000 × 0.9 = 18000`; one `dec` step (0.9) gives `18000 × 0.9 = 16200`; the CUSUM change-point branch then snaps `rate = max(min, achieved × 0.9)` during TCP slow-start, and the observed 5489 implies an achieved of about `5489 / 0.9 ≈ 6099 kbps` at that instant, so the rate falls 18000 to 16200 to 5489 within about 1 s. That snap runs through `_congested`, which sets `ceiling = 5489`. Growth under load is then capped at `ceiling × (1 + probe_margin) = 5489 × 1.2 = 6587`, which matches the observed oscillation between 5489 and about 6360 roughly every 35 s: the upload climbs toward the probe ceiling, the still-high shared RTT reads as congestion, and it snaps back. The upload therefore never nears the 20 Mbit line. This is expected behaviour of the shared-probe design under simultaneous up+down load, not a bug: a single delay signal cannot be attributed to one direction when both are busy.
  - **Deferred fix (not implemented):** cleanly separating the two directions needs a per-direction delay signal, or separate upward and downward probes, so a loaded upload is judged on its own delay rather than the download's. This is tied to the already-deferred ISP-side upload shaping (see `DECISIONS.md` "Follow-up: ISP-side upload shaping (deferred)"); both are deferred together and remain EMULATED, SMOKE ONLY.
- **States:** `HOLD | DECREASE | INCREASE`, baseline RTT, CUSUM sums.
- **Failure:** `rtt_ms is None` (probe lost) → treat as high delay for one step, then hold.
- **Success:**
  - synthetic trace "100→20 Mbps step with rising RTT" → rate converges within 5 steps;
  - steady low delay with high load → rises (after `inc_ticks`) but never above `shape_frac × line`;
  - after a sustained drop with continued load the rate stays near the capacity with rare, backed-off probes; with idle or low load it does not move;
  - no oscillation > ±10% on a flat trace.

### 5.6 `classifier.py`: UNDERSTAND (AI vs baseline)
- **Inputs:** `Flow` features: proto, ports, kbps/pps/size up and down, duration, busy_frac. **No payload.**
- **Outputs:** `(cls, confidence, abstained)`; class ∈ voice/game/video/bulk/best_effort.
- **Baseline rules (`RuleClassifier`):**
  - UDP with remote port in RTC ranges **3478–3481, 8801–8810 (Zoom), 19302–19309 (Meet), 50000–50059 (Teams)** → voice (0.9);
  - UDP, 15–200 pps, mean size < 400 B, < 1.5 Mbps → game (0.6);
  - remote port 443 (TCP/QUIC), 0.5–25 Mbps down, busy_frac < 0.7 → video (0.6);
  - > 5 Mbps sustained, busy_frac ≥ 0.9, duration > 15 s → bulk (0.7);
  - else best_effort (0.5).
- **ML (`MLClassifier`):** LightGBM on the same features; abstain if max probability < `abstain_below`. The model file and its feature order come from `ml/models/flow_lgbm.json`.
- **Corrections:** `correct(flow_key or lan_ip, cls)` → sticky override, `corrected=True`, applied on the next loop (and to live flows).
- **States per flow:** `UNKNOWN →` (≥ 3 samples) `CLASSIFIED | ABSTAINED`; `CORRECTED` is sticky until the flow ends.
- **Failure:** model file missing or corrupt → fall back to rules plus a `start` note.
- **Success:**
  - rules give the expected classes on `fixtures/real_conntrack.txt` / the synthetic flows;
  - ML vs rules macro-F1 on held-out **sessions** reported in `results/ml/`.

### 5.7 `locator.py`: LOCATE (baseline rules; learned attribution = stretch)
- **Inputs:** `Sample`, current shaped rates per WAN direction, rolling baselines (min RTT over a 300 s window per WAN and per device).
- **Output:** `Verdict`.
- **Rules (`RuleLocator`)**, in order:
  1. A device's home excess > `home_excess_ms`, **and** stations show a culprit (highest airtime share with low bitrate or high retries) → `WIFI_STATION(target=culprit MAC)`. Without station data → `WIFI_STATION(target="")` with lower confidence.
  2. WAN internet excess > `internet_excess_ms` and download utilisation ≥ `util` → `LINE_DOWN`.
  3. Same with upload utilisation ≥ `util` → `LINE_UP`. If one LAN host makes ≥ `uploader_share` of upload bytes → `HOME_UPLOADER(target=host IP)`.
  4. Internet excess high with low utilisation → `ISP_PATH` (report only).
  5. Else `NONE`.
  - Confidence = `min(1, excess / (2 × threshold))`.
  - `metric_ms` = the excess that triggered it.
- **States:** baselines, last verdict (verdict events are emitted only on change).
- **Failure:** missing RTTs → `NONE` with `evidence.missing=[…]`.
- **Success:** on scripted fault injection (S1–S4), the correct verdict appears within 3 s; F1 over injected events is reported.

### 5.8 `report.py`: EXPLAIN
- **Inputs:** a verdict, its action and its `VerifyResult`.
- **Output:** one plain-English sentence, e.g. *"21:04 · Your call lagged (+180 ms). Cause: the laptop's download filled the Jio download. Action: call traffic moved to the Voice lane and the download shaped. Result: +22 ms (was +180 ms), kept."*
- **Rules (D8):** templates only for Round 2. A local LLM rephraser is **future work** and is not built; if ever added it only rephrases text and never sees controls.
- **Success:** every verdict × outcome combination produces a sentence with numbers and no placeholders left.

### 5.9 `probe.py`: capability check
- **Inputs:** config, shell. Checks:
  - `modinfo sch_cake`, `ifb`, `act_ctinfo`;
  - `nft --version`, `conntrack --version`;
  - `iw phy` (local or over SSH) contains `AIRTIME_FAIRNESS` / `AQL`.
- **Output:** `Capabilities`, with `level`:
  - **FULL** = cake + nft + airtime;
  - **PARTIAL** = cake + nft + a Wi-Fi iface without airtime;
  - **ADDON** = cake + nft, no Wi-Fi iface;
  - else **DIAGNOSE**.
  - `level_override` in the config wins (`null` or a Level name; ints 0-3 = FULL..DIAGNOSE are accepted as an alias).
- **Success:** fake command outputs for each case give the right level.

### 5.10 `enforcer.py`: ADAPT
- **Inputs:** config, shell, `Action`.
- **Outputs:** commands executed (§6), and an `undo` filled in on every action.
- Methods: `setup()`, `set_rate(wan, dir, kbit)`, `mark_flows(flows)`, `apply(action)`, `undo(action)`, `safe_mode()`, `reset()`.
- **States:** the set of active actions; applied rates.
- **Failure:**
  - a command fails during `apply` → run that action's undo and raise; Policy logs it;
  - `act_ctinfo` missing → ingress without DSCP restore (CAKE flow fairness still protects calls), noted in caps;
  - nft syntax rejected → use the fallback rules (§6 note).
- **Success:** in dry-run, the exact command lists match the recipes in §6 (golden tests). On the PC, `setup()` then `reset()` leaves no trace (`tc qdisc show`, `nft list ruleset`, `ip rule` back to the original).

### 5.11 `policy.py`: DECIDE
- **Inputs:** verdict, sample, rates, active intents, capability level.
- **Output:** a list of `Action`. Mapping:

  | Verdict | Action (if the level allows it) | TTL |
  |---|---|---|
  | `LINE_DOWN` / `LINE_UP` | `RATE_CUT`: rate × 0.85 on that direction (the estimator continues from there) | until verified |
  | `HOME_UPLOADER(ip)` | `HOST_BULK(ip)` | 120 s, renewable |
  | `WIFI_STATION(mac)` | FULL: `AIRTIME(mac, hog_weight)`; PARTIAL/ADDON: none, advice in the Lag Report | 120 s |
  | `ISP_PATH` | if 2 WANs: `PATH(bulk hosts → WAN-2)`; else report only | 300 s |

  Each loop, classifier marks are sent as `MARK` (refreshed, 60 s timeout, not individually verified).
- **Intents:**
  - `boost(ip, minutes)` → `BOOST` (≤ `max_boosts` active, ≤ `boost_max_min`);
  - `correct(flow|ip, cls)` → the classifier override;
  - `cancel(id)`.
- **Guardrails:**
  - one intervention per WAN at a time;
  - none while one is being verified;
  - back-off 60 s after `max_rollbacks_5min` rollbacks (stability);
  - DIAGNOSE level → no actions, only reports;
  - **estimator settle:** a `LINE_DOWN` / `LINE_UP` verdict gets no `RATE_CUT` when the estimator lowered the rate of the same (wan, dir) less than `estimator.policy_settle_s` ago (default 5, 0 = off, must be >= 0), including in the same loop pass. Policy `intervene` takes `est_cuts` and `settle_s`, records each suppression for `drain_suppressed()` and creates no action, so the WAN slot, back-off counters and action ids are untouched. Other WANs, the other direction and every non-rate action are not suppressed. If congestion persists after the window, the policy cuts normally and its `before_ms` is the current (post-estimator) metric. This removes the stacked cut seen on the VM (estimator 0.9 then policy 0.85 within about 1 ms, 90000 → 76500).
  - **Shipped defaults:** because the estimator reacts at a lower delay than the locator, a line cut by the policy is expected only when the estimator has been quiet (floor reached, low load or cooldown) for `policy_settle_s` while the locator still sees excess.
- **Success:** a table-driven test over every verdict × level gives the right actions; guardrails are respected.

### 5.12 `verify.py`: VERIFY
- **Inputs:** an applied action, `before_ms` (median `metric_ms` over the 5 s before), then samples.
- **Output:** `VerifyResult` after `verify.after_s`:
  - **keep** if `after ≤ before × (1 − improve_frac)` or `after ≤ ok_ms`;
  - otherwise **rollback**.
  - **Guard:** if bulk throughput falls below `bulk_guard_frac` of before (and no user boost asked for it) → rollback with a guard reason (no starvation).
- **States per action:** `APPLIED → VERIFYING → KEPT | ROLLED_BACK | EXPIRED`.
- **Failure:** missing samples → extend the wait once, then roll back (be conservative).
- **Success:**
  - synthetic before/after series give keep/rollback exactly as the rules say;
  - 3 rollbacks in 5 min trigger the back-off.

### 5.13 `daemon.py`: the loop
- **States:** `INIT → PROBE → SETUP (static CAKE at shape_frac × line) → RUN ⇄ SAFE → EXIT`.
- **Each loop (interval 1 s):** sample → estimator (log rates on > 2% change) → classify + marks → locate → policy (new interventions; line cuts suppressed within `policy_settle_s` of an estimator cut on the same wan and direction, logged as `suppressed`) → verify (pending) → expire TTLs and intents → update UI state → log.
- **Failure:**
  - any exception inside the loop → log `error`; after 3 within 30 s → `safe_mode()`;
  - SIGINT/SIGTERM → `safe_mode()` (or `reset()` with `--reset-on-exit`);
  - `--seconds`, `--once` and loop-count exits do **not** call `safe_mode()`: rules, a kept RATE_CUT and timed nft entries stay in the kernel. Use `--reset` (or `--reset-on-exit`) after a manual run; the systemd unit's `ExecStopPost --safe-mode` and `lab/testbed.sh` already do;
  - the daemon records the time of every estimator decrease per (wan, dir) and passes it to the policy; a `verify` event gets `estimator_cuts_in_window` when the estimator cut the other direction of that WAN while a `RATE_CUT` was pending (keep/rollback rules are unchanged);
  - the estimator is frozen for a (wan, dir) while a RATE_CUT on it is being verified; an action that expires while verifying is dropped from the verifier (no late verdict, no back-off count);
  - every run ends with a `stop` event; a `tick` event is written every 10 loops;
  - systemd `Restart=on-failure` + `ExecStopPost=python3 -m laglens --safe-mode`.
- **CLI:**
  ```
  python -m laglens --config configs/lab.json [--dry-run] [--level ADDON] [--no-dashboard]
                    [--once] [--seconds N] [--safe-mode] [--reset]
  ```
- **Success:**
  - `--dry-run --seconds 5` on the lab config produces a valid log;
  - with a fake collector replaying a scripted fault, the log shows verdict → action → verify(keep) → report.

### 5.14 `ui/server.py` + `ui/index.html`: dashboard and intent API
- **Inputs:** shared state from the daemon, decision-log tail.
- **Outputs:** HTTP on `dashboard.port` (stdlib `http.server`, threaded). Endpoints in §7.
- **Dashboard must show (brief):**
  - **latency, jitter, loss, throughput, queue depth, fairness**;
  - plus level, current verdict, active actions and boosts with countdown, and Lag Reports;
  - a **"Boost my call for N min"** form and a **"correct class"** control.
- **Failure:** UI errors never stop the daemon (separate thread).
- **Success:** `GET /api/state` returns the schema in §7. A boost via the API shows up as an `intent` + `action` in the log.

## 6. Enforcement recipes (with undo)

**Verify the syntax in the Linux VM (spec 04, task 6)** and update here if anything differs.

**Setup per WAN** (upload on WAN egress, download on the IFB, with DSCP restore):
```bash
tc qdisc replace dev $WAN root cake bandwidth ${UP}kbit diffserv4 dual-srchost nat
ip link add $IFB type ifb 2>/dev/null; ip link set $IFB up
tc qdisc del dev $WAN ingress 2>/dev/null; tc qdisc add dev $WAN handle ffff: ingress
tc filter add dev $WAN parent ffff: protocol all prio 10 matchall \
   action ctinfo dscp 63 128 action mirred egress redirect dev $IFB
# fallback if act_ctinfo is missing:  ... matchall action mirred egress redirect dev $IFB
tc qdisc replace dev $IFB root cake bandwidth ${DOWN}kbit diffserv4 dual-dsthost nat ingress
# undo: tc qdisc del dev $WAN root; tc qdisc del dev $WAN ingress; ip link del $IFB
```
**Rate:** `tc qdisc change dev $WAN root cake bandwidth ${K}kbit` (upload), same on `$IFB` (download).

**nftables** (`nft -f` from a generated file; one table, IPv4 + IPv6). Chain names are `mark_fwd` and `mark_pre`: nft rejects `fwd` (a statement keyword) as a chain name (found in the first VM run). Dry check on the VM: `PYTHONPATH=$PWD python3 -c 'from laglens.net.commands import nft_table; print(nft_table("r0"))' > /tmp/ll.nft` then `sudo ip netns exec ll-rtr nft -c -f /tmp/ll.nft` (add `fallback=True` for the fallback rules):
```
table inet laglens {
  set voice4 { type ipv4_addr . inet_proto . inet_service; flags timeout; timeout 60s; }
  set voice6 { type ipv6_addr . inet_proto . inet_service; flags timeout; timeout 60s; }
  # same pairs for: game4/6, video4/6, bulk4/6
  set bulkhost4 { type ipv4_addr; flags timeout; }   set bulkhost6 { type ipv6_addr; flags timeout; }
  set boost4    { type ipv4_addr; flags timeout; }   set boost6    { type ipv6_addr; flags timeout; }
  set path2_4   { type ipv4_addr; flags timeout; }   set path2_6   { type ipv6_addr; flags timeout; }
  chain mark_fwd {
    type filter hook forward priority mangle; policy accept;
    iifname "$LAN" ip  saddr . meta l4proto . th sport @voice4 ip  dscp set ef  ct mark set ct mark and 0xffffff00 or 0xae
    iifname "$LAN" ip6 saddr . meta l4proto . th sport @voice6 ip6 dscp set ef  ct mark set ct mark and 0xffffff00 or 0xae
    # game: cs4 / 0xa0 · video: af41 / 0xa2 · bulk: cs1 / 0x88   (ct mark low byte = DSCP | 0x80)
    iifname "$LAN" ip  saddr @bulkhost4 ip  dscp set cs1 ct mark set ct mark and 0xffffff00 or 0x88
    iifname "$LAN" ip  saddr @boost4    ip  dscp set ef  ct mark set ct mark and 0xffffff00 or 0xae   # last = wins
    # + ip6 twins of the two host rules
  }
  chain mark_pre {
    type filter hook prerouting priority mangle; policy accept;
    iifname "$LAN" ct state new ip  saddr @path2_4 ct mark set ct mark or 0x200
    iifname "$LAN" ct state new ip6 saddr @path2_6 ct mark set ct mark or 0x200
    ct mark and 0x200 == 0x200 meta mark set meta mark or 0x200
  }
}
```
**Fallback** if nft rejects the `ct mark … and … or …` form: mark DSCP in the class rules, then add one last rule `iifname "$LAN" ct mark set ip dscp or 0x80` (v4) and the v6 twin, and disable PATH.

- **Marks per loop:** `mark_flows` writes, per classified flow, a `destroy element` line then an `add element ... timeout 60s` line into a temp file and runs a single `nft -f <file>` (v4 and v6 together). One file is one atomic kernel transaction.
  - **Why:** `add element` on an element that already exists does not touch its expiry. A VM showed `expires 39s857ms` 20 s after a re-add on a 60 s set, so marks would die 60 s after first sight.
  - **Why `destroy`:** `delete element` of an absent element fails with ENOENT and aborts the whole batch. `destroy element` is documented as "does not fail if it does not exist" ([nft(8)](https://www.netfilter.org/projects/nftables/manpage.html)). It needs nft >= 1.0.8 and kernel >= 6.3 (Ubuntu 24.04 nominal: nft 1.0.9, kernel 6.8; the VM actually has nft 1.1.6 and kernel 7.0.0). The probe reads `nft --version` and `uname -r`; below nft 1.0.8 or kernel 6.3 `Capabilities.nft_destroy` is false, a note is logged at start, and `nft_refresh(..., destroy=False)` emits `add`, `delete`, `add ... timeout` instead (never ENOENT, same one-transaction rule).
  - **Same builder for host actions:** `HOST_BULK`, `BOOST`, `PATH` and `MARK` use `nft_refresh` when they have a timeout. `Enforcer.apply` writes the refresh lines to one temp file and runs a single `nft -f`, so a failed `add` leaves the old element in place (atomic, like `mark_flows`). `nft_add` is for first insertion only.
  - **Status: UNVERIFIED on a kernel.** Run on the VM (single line, from `/home/uma/Laglens`; uses a throwaway `unshare -n` namespace, expect `OK expires=5Xs`, exit 0):
    ```
    cd /home/uma/Laglens && sudo unshare -n sh -c 'nft add table inet tt && nft "add set inet tt s { type ipv4_addr; flags timeout; timeout 60s; }" && nft add element inet tt s "{ 10.9.9.9 }" && sleep 20 && printf "destroy element inet tt s { 10.9.9.9 }\nadd element inet tt s { 10.9.9.9 timeout 60s }\n" | nft -f - && nft list set inet tt s | tee /dev/stderr | grep -Eq "expires ([0-9]+m)?(5[6-9]|60)s|expires 1m" && echo OK || echo FAIL'
    ```
    Also: `cd /home/uma/Laglens && sudo python3 -m unittest tests.test_nft_refresh_linux -v` (the test is skipped unless Linux, root and nft are present).
- **PATH (WAN-2):**
  ```
  ip route replace default via $GW2 dev $WAN2 table 200
  ip rule add fwmark 0x200/0x200 lookup 200 priority 100
  sysctl -w net.ipv4.conf.$WAN2.rp_filter=2
  ```
  Undo: `ip rule del fwmark 0x200/0x200 lookup 200; ip route flush table 200`. Only *new* connections move, so existing flows aren't broken by NAT.
- **AIRTIME:** `[ssh $AP] iw dev $WLAN station set $MAC airtime_weight $W`. Undo: weight `default_weight` (256).
- **Safe mode:**
  - delete the `inet laglens` table and the ip rules;
  - CAKE stays at static `shape_frac × line`;
  - Wi-Fi weights back to 256.
- **Reset:** safe mode plus removing all qdiscs and IFBs.
- **NAT for the home** (made by `deploy/pc_gateway_setup.sh`, not the daemon): a `table ip laglens_nat` with postrouting `masquerade` on each WAN. If the WAN has IPv6, add `table ip6 laglens_nat6` masquerade too. The lab covers IPv6 fully.

## 7. HTTP API (`ui/server.py`)

**Access (D13):** localhost (`127.0.0.1`) is the primary access method. Authenticated LAN access is also supported for phone and laptop demonstrations. No unauthenticated or public exposure.
- **Loopback bind:** `GET /` and `GET /api/*` work without a token; POSTs still go through validation and the rate limit.
- **LAN bind** (`dashboard.host` = the LAN IP): **every** request except `GET /` (static page, no data) needs `Authorization: Bearer <token>`; no token → 401. The token is 32 random bytes, printed once at start, never logged, never in the URL query, and kept in a local file with mode 0600.
- **Origin/CORS:** CORS stays off. State-changing requests must carry the bearer header (a browser page on another origin cannot add it), and the server rejects a `Host` header that is not the bound address (blocks DNS rebinding).
- **Firewall scope:** `deploy/pc_gateway_setup.sh` adds an nft input rule that accepts the dashboard port only from the LAN interface and drops it on every WAN interface.
- On the PC the VM's localhost is not the Windows host's localhost: reach it from Windows with an SSH tunnel (`ssh -L 8080:127.0.0.1:8080 <vm>`), which keeps the bind on loopback.

| Method | Path | Body / returns |
|---|---|---|
| GET | `/` | dashboard HTML |
| GET | `/api/state` | JSON below |
| GET | `/api/events?since=<ts>` | decision-log events newer than ts |
| POST | `/api/intent/boost` | `{"ip":"192.168.29.120","minutes":30}` → `{"action_id":…}` or 409 if limits exceeded |
| POST | `/api/intent/correct` | `{"flow":"udp|…"}` or `{"ip":…}`, `"cls":"voice"` |
| POST | `/api/intent/cancel` | `{"action_id":…}` |

```json
{"ts": 0, "level": "ADDON",
 "wans": [{"name":"wan1","rx_mbps":0,"tx_mbps":0,"rtt_ms":0,"jitter_ms":0,"loss_pct":0,"down_kbit":0,"up_kbit":0}],
 "devices": [{"name":"call-laptop","ip":"10.0.1.2","rtt_ms":0,"jitter_ms":0,"loss_pct":0,"classes":{"voice":1}}],
 "queues": [{"iface":"ifb-r1","tin":"Voice","avg_delay_ms":0,"peak_delay_ms":0,"backlog_kb":0,"drops":0}],
 "fairness": {"jain_hosts_down": 1.0},
 "verdict": {"kind":"NONE","target":"","confidence":0,"metric_ms":0},
 "actions_active": [], "boosts": [{"ip":"…","expires_in_s":0}],
 "reports": ["…"], "cpu_percent": 0}
```
- **Jitter** = mean absolute difference of consecutive probe RTTs over the last 10 s.
- **Fairness** = Jain's index over per-LAN-host download throughput (hosts > 100 kbit/s): `(Σx)² / (n·Σx²)`.

## 8. ML data formats

- `ml/record_flows.py --config … --label <class> --session <id> --minutes N` appends flow feature rows each second to `ml/data/flows.csv`.
- **Columns:**
  ```
  session_id, ts, label, label_source(generator|app|manual), proto_udp, family, remote_port,
  rport_rtc, rport_443, kbps_up, kbps_down, pps_up, pps_down, size_up, size_down, duration_s, busy_frac
  ```
- `ml/train_classifier.py` makes a **train/test split by `session_id`** (no leakage), trains LightGBM and picks the abstain threshold on validation. It writes:
  - `ml/models/flow_lgbm.txt`;
  - `ml/models/flow_lgbm.json` (features, labels, threshold, metrics);
  - `results/ml/report.md` (macro-F1 and confusion matrix for **rules vs ML**, abstain rate).

## 9. Results format

```
results/<YYYYMMDD>/<scenario>/<arm>/run<k>/
   summary.json  manifest.txt  idle_rtt.txt  load_rtt.txt  download.json  decisions.jsonl (LagLens arm)
results/<YYYYMMDD>/REPORT.md  charts/*.png
```
- `summary.json` = the `lab/summarize.py` fields, plus `loss_pct`, `settle_time_s` (S2), `jain` (S3), `cpu_percent`, `label` (EMULATED / REAL HOME).
- `manifest.txt` holds the kernel, versions, impairment settings and seed: this is the reproducibility evidence.
