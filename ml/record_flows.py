"""Record labelled flow feature rows for classifier training (docs/02 section 8).

Run in the lab router namespace while a generator from ml/generators/ is running:
  sudo ip netns exec ll-rtr python3 -m ml.record_flows --config configs/lab.json \
      --label voice --session voice-01 --minutes 3

Rows come from the live Collector and laglens.brain.classifier.features(), the same function
the daemon uses, so training and live vectors cannot drift. Stdlib only.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time

from laglens.brain.classifier import CLASSES, FEATURE_NAMES, RTC_PORTS, features

COLUMNS = ["session_id", "ts", "label", "label_source", "proto_udp", "family", "remote_port",
           "rport_rtc", "rport_443", "kbps_up", "kbps_down", "pps_up", "pps_down",
           "size_up", "size_down", "duration_s", "busy_frac"]
SOURCES = ("generator", "app", "manual")
# Classifier feature name -> CSV column, where they differ.
CSV_FOR = {"is_udp": "proto_udp"}
DEFAULT_OUT = "ml/data/flows.csv"


def flow_row(flow, session_id: str, ts: float, label: str, label_source: str) -> dict:
    """One CSV row. Feature values come from features(); the rest are derived from the flow."""
    f = features(flow)
    port = int(flow.remote_port)
    row = {"session_id": session_id, "ts": round(ts, 3), "label": label,
           "label_source": label_source, "family": int(flow.family),
           "rport_rtc": 1 if any(lo <= port <= hi for lo, hi in RTC_PORTS) else 0,
           "rport_443": 1 if port == 443 else 0}
    for name in FEATURE_NAMES:
        row[CSV_FOR.get(name, name)] = f[name]
    return {c: row[c] for c in COLUMNS}


def append_rows(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        w.writerows(rows)


def record(collector, session_id: str, label: str, label_source: str, seconds: float,
           out: str, lan_ip: str = "", sleep=time.sleep, clock=time.time) -> int:
    """Sample once per collector interval for `seconds`; append rows per flow. Returns rows written."""
    interval = getattr(getattr(collector, "cfg", None), "interval_s", 1.0)
    end = clock() + seconds
    n = 0
    first = True
    while clock() < end:
        s = collector.sample()
        if first:  # the first sample has no rates yet (needs a previous counter reading)
            first = False
        else:
            rows = [flow_row(f, session_id, s.ts, label, label_source) for f in s.flows
                    if not lan_ip or f.lan_ip == lan_ip]
            if rows:
                append_rows(out, rows)
                n += len(rows)
        sleep(interval)
    return n


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="ml.record_flows", description=__doc__.split("\n")[0])
    p.add_argument("--config", required=True)
    p.add_argument("--label", required=True, choices=CLASSES)
    p.add_argument("--session", required=True, help="session id; the train/test split is by this")
    p.add_argument("--minutes", type=float, required=True)
    p.add_argument("--label-source", default="generator", choices=SOURCES)
    p.add_argument("--lan-ip", default="", help="only record flows of this LAN host")
    p.add_argument("--out", default=DEFAULT_OUT)
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.minutes <= 0:
        print("record_flows: --minutes must be > 0", file=sys.stderr)
        return 2
    from laglens.core import config as cfgmod
    from laglens.core.shell import Shell
    from laglens.sense.collector import Collector
    try:
        cfg = cfgmod.load(args.config)
    except cfgmod.ConfigError as e:
        print(f"record_flows: {e}", file=sys.stderr)
        return 2
    collector = Collector(cfg, Shell(False))
    try:
        n = record(collector, args.session, args.label, args.label_source,
                   args.minutes * 60, args.out, args.lan_ip)
    except KeyboardInterrupt:
        n = -1
    finally:
        collector.close()
    print(f"record_flows: session {args.session} label {args.label}: rows appended to {args.out}"
          if n >= 0 else "record_flows: interrupted (rows already written are kept)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
