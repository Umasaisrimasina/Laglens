"""Parse `ping -c 1` output into an RTT in ms."""
from __future__ import annotations
import re
from typing import Optional

_TIME = re.compile(r"time[=<]\s*([0-9.]+)\s*ms")


def parse_ping(text: str) -> Optional[float]:
    """RTT in ms of the first reply, or None when no reply was received."""
    m = _TIME.search(text or "")
    return float(m.group(1)) if m else None
