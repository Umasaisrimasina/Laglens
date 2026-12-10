"""UNDERSTAND: flow classification from headers, sizes and timing only (docs/02 5.6)."""
from __future__ import annotations

from laglens.core.contracts import Flow

# Fixed order: shared with ml/ (same function builds training and live vectors).
FEATURE_NAMES = ["is_udp", "remote_port", "kbps_up", "kbps_down", "pps_up", "pps_down",
                 "size_up", "size_down", "duration_s", "busy_frac"]

RTC_PORTS = ((3478, 3481), (8801, 8810), (19302, 19309), (50000, 50059))


def features(flow: Flow) -> dict:
    return {
        "is_udp": 1.0 if flow.proto == "udp" else 0.0,
        "remote_port": float(flow.remote_port),
        "kbps_up": flow.kbps_up, "kbps_down": flow.kbps_down,
        "pps_up": flow.pps_up, "pps_down": flow.pps_down,
        "size_up": flow.size_up, "size_down": flow.size_down,
        "duration_s": flow.duration_s, "busy_frac": flow.busy_frac,
    }


class RuleClassifier:
    """Baseline rules. predict() returns (cls, confidence, abstained)."""

    def __init__(self, abstain_below: float = 0.6):
        self.abstain_below = abstain_below

    def predict(self, flow: Flow) -> tuple[str, float, bool]:
        cls, conf = self._rules(flow)
        return cls, conf, conf < self.abstain_below

    @staticmethod
    def _rules(f: Flow) -> tuple[str, float]:
        udp = f.proto == "udp"
        total_kbps = f.kbps_up + f.kbps_down
        if udp and any(lo <= f.remote_port <= hi for lo, hi in RTC_PORTS):
            return "voice", 0.9
        if (udp and 15 <= max(f.pps_up, f.pps_down) <= 200
                and max(f.size_up, f.size_down) < 400 and total_kbps < 1500):
            return "game", 0.6
        if (f.remote_port == 443 and 500 <= f.kbps_down <= 25000 and f.busy_frac < 0.7):
            return "video", 0.6
        if max(f.kbps_up, f.kbps_down) > 5000 and f.busy_frac >= 0.9 and f.duration_s > 15:
            return "bulk", 0.7
        return "best_effort", 0.5
