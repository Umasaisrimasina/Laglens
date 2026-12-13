#!/usr/bin/env python3
"""Summarise the REAL HOME quick test (manual procedure).

Input:  <root>/S1/<arm>/run<k>/{idle_rtt.txt,load_rtt.txt[,ping_raw.txt][,manifest.txt]}
Output: <root>/summary.json and <root>/REPORT.md

Per run: idle median, load p50/p95/p99, added p95 = load p95 - idle median, loss %, goodput Mbps
(WAN rx bytes over the load window). Per arm: median [min to max]. Missing inputs show n/a.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

LABEL = ("REAL HOME quick test (manual procedure, no automated gate; UTM VM gateway on MacBook Air M5 "
         "via USB Ethernet; Airtel 40 Mbps; one wired client; IPv4 only; gateway-side ping 100 ms; "
         "N={n}; 13 Dec 2026)")

TIME_RE = re.compile(r"time[=<]\s*([0-9.]+)\s*ms")
SEQ_RE = re.compile(r"icmp_seq[=:]\s*(\d+)")
FOOT_RE = re.compile(r"(\d+)\s+packets transmitted,\s*(\d+)\s+(?:packets )?received")


def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def agg(values):
    v = [x for x in values if x is not None]
    if not v:
        return None
    return {"med": statistics.median(v), "min": min(v), "max": max(v), "n": len(v)}


def fmt(a, nd=1):
    if a is None:
        return "n/a"
    if a["n"] == 1:
        return f"{a['med']:.{nd}f}"
    return f"{a['med']:.{nd}f} [{a['min']:.{nd}f} to {a['max']:.{nd}f}]"


def read_text(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return None


def parse_ping(text):
    """Return (rtts_ms, seqs, footer) from raw `ping -D` text or parsed `epoch seq ttl rtt` lines."""
    rtts, seqs, footer = [], [], None
    for line in (text or "").splitlines():
        m = FOOT_RE.search(line)
        if m:
            footer = (int(m.group(1)), int(m.group(2)))
            continue
        t, s = TIME_RE.search(line), SEQ_RE.search(line)
        if t:
            rtts.append(float(t.group(1)))
            if s:
                seqs.append(int(s.group(1)))
            continue
        parts = line.split()
        if len(parts) == 4:
            try:
                float(parts[0])
                seqs.append(int(parts[1]))
                rtts.append(float(parts[3]))
            except ValueError:
                pass
    return rtts, seqs, footer


def loss_pct(load_footer, load_seqs, raw_footer):
    if load_footer and load_footer[0] > 0:
        return 100.0 * (load_footer[0] - load_footer[1]) / load_footer[0]
    if len(load_seqs) >= 2:
        span = max(load_seqs) - min(load_seqs) + 1
        return 100.0 * (span - len(set(load_seqs))) / span
    if raw_footer and raw_footer[0] > 0:
        return 100.0 * (raw_footer[0] - raw_footer[1]) / raw_footer[0]
    return None


def read_kv(path):
    d = {}
    for line in (read_text(path) or "").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    return d


def num(d, *keys):
    for k in keys:
        try:
            return float(d[k])
        except (KeyError, ValueError):
            continue
    return None


def goodput_mbps(run_dir: Path):
    d = read_kv(run_dir / "manifest.txt")
    for f in sorted(run_dir.glob("wan_bytes*")):
        for k, v in read_kv(f).items():
            d.setdefault(k, v)
    rx0 = num(d, "wan_rx_bytes_start", "rx_bytes_start", "rx_start")
    rx1 = num(d, "wan_rx_bytes_end", "rx_bytes_end", "rx_end")
    load_s = num(d, "load_s")
    if rx0 is None or rx1 is None or not load_s or load_s <= 0 or rx1 < rx0:
        return None
    return (rx1 - rx0) * 8 / load_s / 1e6


def run_metrics(run_dir: Path) -> dict:
    idle, _, _ = parse_ping(read_text(run_dir / "idle_rtt.txt"))
    load, lseq, lfoot = parse_ping(read_text(run_dir / "load_rtt.txt"))
    _, _, rfoot = parse_ping(read_text(run_dir / "ping_raw.txt"))
    idle_med = statistics.median(idle) if idle else None
    p95 = pct(load, 95)
    return {
        "run": run_dir.name,
        "idle_median_ms": idle_med,
        "load_p50_ms": pct(load, 50),
        "load_p95_ms": p95,
        "load_p99_ms": pct(load, 99),
        "added_p95_ms": (p95 - idle_med) if (p95 is not None and idle_med is not None) else None,
        "loss_pct": loss_pct(lfoot, lseq, rfoot),
        "goodput_mbps": goodput_mbps(run_dir),
        "load_samples": len(load),
    }


METRICS = [("idle_median_ms", "Idle median (ms)"), ("load_p50_ms", "Load p50 (ms)"),
           ("load_p95_ms", "Load p95 (ms)"), ("load_p99_ms", "Load p99 (ms)"),
           ("added_p95_ms", "Added p95 (ms)"), ("loss_pct", "Loss (%)"),
           ("goodput_mbps", "Goodput (Mbps)")]


def collect(root: Path) -> dict:
    s1 = root / "S1"
    arms = {}
    if s1.is_dir():
        for a in sorted(p for p in s1.iterdir() if p.is_dir()):
            runs = sorted((r for r in a.iterdir() if r.is_dir() and r.name.startswith("run")),
                          key=lambda r: (len(r.name), r.name))
            if runs:
                arms[a.name] = [run_metrics(r) for r in runs]
    return arms


def build(root: Path):
    arms = collect(root)
    if not arms:
        return None, None
    ns = {a: len(r) for a, r in arms.items()}
    n = max(ns.values())
    label = LABEL.format(n=n if len(set(ns.values())) == 1 else
                         "/".join(f"{a}={c}" for a, c in ns.items()))
    summary = {"label": label, "arms": {}}
    for a, runs in arms.items():
        summary["arms"][a] = {"n": len(runs), "runs": runs,
                              "median_min_max": {k: agg([r[k] for r in runs]) for k, _ in METRICS}}
    out = [f"# {label}", "", "## S1 download during a call, per arm: median [min to max]", ""]
    hdr = ["Metric"] + [f"{a} (N={ns[a]})" for a in arms]
    rows = [[title] + [fmt(summary["arms"][a]["median_min_max"][k], 2 if k == "loss_pct" else 1)
                       for a in arms] for k, title in METRICS]
    out += ["| " + " | ".join(hdr) + " |", "|" + "|".join("---" for _ in hdr) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    for a, runs in arms.items():
        out += ["", f"## Per run: {a}", "",
                "| Run | Idle med | p50 | p95 | p99 | Added p95 | Loss % | Goodput Mbps |",
                "|---|---|---|---|---|---|---|---|"]
        for r in runs:
            def c(k, nd=1):
                return "n/a" if r[k] is None else f"{r[k]:.{nd}f}"
            out.append(f"| {r['run']} | {c('idle_median_ms')} | {c('load_p50_ms')} | {c('load_p95_ms')} | "
                       f"{c('load_p99_ms')} | {c('added_p95_ms')} | {c('loss_pct', 2)} | {c('goodput_mbps')} |")
    out += ["", "Added p95 = load p95 minus idle median. Goodput = WAN rx bytes over the load window. "
                "n/a means the input was missing."]
    return summary, "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", help="e.g. results/20261213/real_home_quick")
    args = ap.parse_args(argv)
    root = Path(args.root)
    summary, report = build(root)
    if summary is None:
        print(f"error: no arm folders with run<k> directories under {root / 'S1'}", file=sys.stderr)
        return 2
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (root / "REPORT.md").write_text(report)
    print(f"wrote {root / 'summary.json'} and {root / 'REPORT.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
