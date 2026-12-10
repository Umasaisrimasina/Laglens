"""Parse `iperf3 -J` output."""
from __future__ import annotations
import json
from typing import Optional


def parse_iperf3_goodput_mbps(text: str) -> Optional[float]:
    """Receiver-side goodput in Mbit/s (sum_received, else sum_sent), or None if absent/invalid."""
    try:
        end = json.loads(text)["end"]
    except (ValueError, KeyError, TypeError):
        return None
    for key in ("sum_received", "sum_sent"):
        s = end.get(key) if isinstance(end, dict) else None
        if isinstance(s, dict) and "bits_per_second" in s:
            return float(s["bits_per_second"]) / 1e6
    return None
