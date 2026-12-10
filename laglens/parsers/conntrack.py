"""Parse `conntrack -L -o extended` into flow records."""
from __future__ import annotations
import ipaddress
import re
from dataclasses import dataclass
from typing import Optional

from laglens.core.contracts import Flow

_KV = re.compile(r"(\w+)=(\S+)")
_FAMILY = {"ipv4": 4, "ipv6": 6}


@dataclass
class ConntrackEntry:
    proto: str                 # "tcp" | "udp" | "icmp" | ...
    family: int                # 4 | 6
    src: str; dst: str; sport: int; dport: int          # original direction
    orig_packets: int; orig_bytes: int
    reply_packets: int; reply_bytes: int
    mark: int = 0


def _parse_line(line: str) -> Optional[ConntrackEntry]:
    parts = line.split()
    if len(parts) < 4 or parts[0] not in _FAMILY:
        return None
    pairs = _KV.findall(line)
    # Each direction contributes src, dst, [sport, dport], packets, bytes: split at the second "src".
    idx = [i for i, (k, _) in enumerate(pairs) if k == "src"]
    if len(idx) < 2:
        return None
    orig, reply = pairs[idx[0]:idx[1]], pairs[idx[1]:]
    o = dict(orig)
    r = {}
    for k, v in reply:
        if k == "mark":
            break
        r.setdefault(k, v)
    mark = dict(pairs).get("mark", "0")
    try:
        return ConntrackEntry(
            proto=parts[2], family=_FAMILY[parts[0]],
            src=o["src"], dst=o["dst"],
            sport=int(o.get("sport", 0)), dport=int(o.get("dport", 0)),
            orig_packets=int(o.get("packets", 0)), orig_bytes=int(o.get("bytes", 0)),
            reply_packets=int(r.get("packets", 0)), reply_bytes=int(r.get("bytes", 0)),
            mark=int(mark),
        )
    except (KeyError, ValueError):
        return None


def parse_conntrack(text: str) -> list[ConntrackEntry]:
    """All parseable entries (including non-TCP/UDP). Use lan_flows() to filter."""
    out = []
    for line in (text or "").splitlines():
        e = _parse_line(line)
        if e:
            out.append(e)
    return out


def lan_flows(entries: list[ConntrackEntry], lan_cidr4: str, lan_cidr6: str = "") -> list[Flow]:
    """LAN-originated TCP/UDP entries as Flow objects (counters are cumulative; rates come later)."""
    nets = {4: ipaddress.ip_network(lan_cidr4, strict=False)}
    if lan_cidr6:
        nets[6] = ipaddress.ip_network(lan_cidr6, strict=False)
    flows = []
    for e in entries:
        if e.proto not in ("tcp", "udp") or e.family not in nets:
            continue
        try:
            if ipaddress.ip_address(e.src) not in nets[e.family]:
                continue
        except ValueError:
            continue
        flows.append(Flow(
            key=f"{e.proto}|{e.src}|{e.sport}|{e.dst}|{e.dport}",
            proto=e.proto, family=e.family,
            lan_ip=e.src, lan_port=e.sport, remote_ip=e.dst, remote_port=e.dport,
        ))
    return flows
