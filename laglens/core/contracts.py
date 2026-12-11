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
    nft_destroy: bool = True   # nft >= 1.0.8: `destroy element` is available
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
