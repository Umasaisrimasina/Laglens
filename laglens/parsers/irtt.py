"""Parse `irtt client -o - ` JSON output into a list of RTTs."""
from __future__ import annotations
import json


def parse_irtt_rtts_ms(text: str) -> list[float]:
    """Round-trip times in ms for answered probes; lost probes (no rtt) are skipped."""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return []
    out = []
    for r in (data.get("round_trips") or []) if isinstance(data, dict) else []:
        rtt = ((r.get("delay") or {}).get("rtt")) if isinstance(r, dict) else None
        if rtt is not None:
            out.append(float(rtt) / 1e6)  # irtt reports nanoseconds
    return out
