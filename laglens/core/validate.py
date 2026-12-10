"""Input validation for every value that reaches a command (docs/09 T2).

All functions return the validated (normalised) value or raise ValueError.
Stdlib only; independent of contracts.py.
"""
import ipaddress
import re

CLASSES = ("voice", "game", "video", "bulk", "best_effort")

_IFACE_RE = re.compile(r"[A-Za-z0-9_.:-]{1,15}")
_MAC_RE = re.compile(r"[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}")
_PORT_RE = re.compile(r"[0-9]{1,5}")
_PROTOS = ("tcp", "udp", "icmp", "icmpv6")


def ip(s):
    """IPv4 or IPv6 address; returns the normalised string."""
    if not isinstance(s, str) or s != s.strip():
        raise ValueError(f"invalid IP address: {s!r}")
    try:
        return str(ipaddress.ip_address(s))
    except ValueError:
        raise ValueError(f"invalid IP address: {s!r}") from None


def mac(s):
    """MAC like aa:bb:cc:dd:ee:ff; returns lower case."""
    if not isinstance(s, str) or not _MAC_RE.fullmatch(s):
        raise ValueError(f"invalid MAC address: {s!r}")
    return s.lower()


def iface(s):
    """Interface name, 1-15 chars of [A-Za-z0-9_.:-]."""
    if not isinstance(s, str) or not _IFACE_RE.fullmatch(s):
        raise ValueError(f"invalid interface name: {s!r}")
    return s


def cls(s):
    """Traffic class name from the TrafficClass enum values."""
    if not isinstance(s, str) or s not in CLASSES:
        raise ValueError(f"invalid class: {s!r}")
    return s


def minutes(n):
    """Integer 1-60 (bool and non-int rejected)."""
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 60:
        raise ValueError(f"invalid minutes (need int 1-60): {n!r}")
    return n


def flow_key(s):
    """Flow key 'proto|lan_ip|lan_port|remote_ip|remote_port'."""
    if not isinstance(s, str):
        raise ValueError(f"invalid flow key: {s!r}")
    parts = s.split("|")
    if len(parts) != 5 or parts[0] not in _PROTOS:
        raise ValueError(f"invalid flow key: {s!r}")
    proto, lan_ip, lan_port, remote_ip, remote_port = parts
    for p in (lan_port, remote_port):
        if not _PORT_RE.fullmatch(p) or int(p) > 65535:
            raise ValueError(f"invalid flow key port: {s!r}")
    try:
        return "|".join((proto, ip(lan_ip), lan_port, ip(remote_ip), remote_port))
    except ValueError:
        raise ValueError(f"invalid flow key: {s!r}") from None
