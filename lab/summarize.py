#!/usr/bin/env python3
"""Summarise one testbed run directory: probe RTT percentiles idle vs under load,
latency increase under load, and download goodput. Writes summary.json and prints it."""
import json
import statistics
import sys
from pathlib import Path


def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 2)


def load(path):
    try:
        return [float(x) for x in Path(path).read_text().split()]
    except FileNotFoundError:
        return []


def main():
    d = Path(sys.argv[1])
    idle, busy = load(d / "idle_rtt.txt"), load(d / "load_rtt.txt")
    goodput = None
    try:
        j = json.loads((d / "download.json").read_text())
        goodput = round(j["end"]["sum_received"]["bits_per_second"] / 1e6, 1)
    except (FileNotFoundError, KeyError, json.JSONDecodeError):
        pass
    summary = {
        "label": "EMULATED (netns)",
        "probe_samples": {"idle": len(idle), "load": len(busy)},
        "idle_ms": {"p50": pct(idle, 50), "p95": pct(idle, 95), "p99": pct(idle, 99)},
        "load_ms": {"p50": pct(busy, 50), "p95": pct(busy, 95), "p99": pct(busy, 99)},
        "jitter_ms_load": round(statistics.pstdev(busy), 2) if len(busy) > 1 else None,
        "download_goodput_mbps": goodput,
    }
    if idle and busy:
        summary["latency_increase_under_load_ms_p95"] = round(pct(busy, 95) - pct(idle, 50), 2)
    (d / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
