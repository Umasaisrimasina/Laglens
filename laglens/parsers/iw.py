"""Parse `iw dev <wlan> station dump` into Station objects."""
from __future__ import annotations
import re
from typing import Optional

from laglens.core.contracts import Station

_HEAD = re.compile(r"^Station\s+([0-9a-fA-F:]{17})\b")
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _num(s: str) -> Optional[float]:
    m = _NUM.search(s)
    return float(m.group(0)) if m else None


def _int(fields: dict, key: str) -> Optional[int]:
    v = _num(fields[key]) if key in fields else None
    return None if v is None else int(v)


def _station(mac: str, f: dict) -> Station:
    return Station(
        mac=mac.lower(),
        signal_dbm=_int(f, "signal"),
        tx_bitrate_mbps=_num(f["tx bitrate"]) if "tx bitrate" in f else None,
        tx_packets=_int(f, "tx packets") or 0,
        tx_retries=_int(f, "tx retries") or 0,
        tx_failed=_int(f, "tx failed") or 0,
        tx_duration_us=_int(f, "tx duration"),
        airtime_weight=_int(f, "airtime weight"),
    )


def parse_iw_station_dump(text: str) -> list[Station]:
    stations: list[Station] = []
    mac, fields = None, {}
    for line in (text or "").splitlines():
        m = _HEAD.match(line)
        if m:
            if mac:
                stations.append(_station(mac, fields))
            mac, fields = m.group(1), {}
        elif mac and ":" in line:
            k, v = line.split(":", 1)
            fields.setdefault(k.strip(), v.strip())
    if mac:
        stations.append(_station(mac, fields))
    return stations


def airtime_shares(stations: list[Station]) -> dict[str, float]:
    """Share (0..1) of the summed tx_duration_us per MAC; stations without a duration are skipped."""
    tot = sum(s.tx_duration_us for s in stations if s.tx_duration_us)
    if tot <= 0:
        return {}
    return {s.mac: s.tx_duration_us / tot for s in stations if s.tx_duration_us}
