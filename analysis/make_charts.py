#!/usr/bin/env python3
"""PNG charts for results/<date>/ in the UI style (black and grey, no colour; docs/10).

  python3 analysis/make_charts.py results/<date> [--out results/<date>/charts]

Needs matplotlib (imported lazily; exit 3 with a message if missing). One chart per metric,
EMULATED and REAL HOME in separate files (<label>_<chart>.png). Bars show the median over
runs, whiskers the min and max. Existing PNGs are not overwritten unless --force.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analysis import summarize_matrix as sm  # noqa: E402

GREYS = {"none": "#BBBBBB", "none-AA": "#DDDDDD", "static": "#888888", "autorate": "#555555",
         "laglens": "#000000"}


def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        return None


def bar_chart(plt, path, title, ylabel, per_arm, note):
    """per_arm: {arm: agg dict or None}."""
    arms = [a for a in sm.ARM_ORDER if a in per_arm and per_arm[a]] + \
           [a for a in per_arm if a not in sm.ARM_ORDER and per_arm[a]]
    if not arms:
        return False
    fig, ax = plt.subplots(figsize=(6, 3.6), dpi=130)
    meds = [per_arm[a]["med"] for a in arms]
    lo = [per_arm[a]["med"] - per_arm[a]["min"] for a in arms]
    hi = [per_arm[a]["max"] - per_arm[a]["med"] for a in arms]
    ax.bar(arms, meds, color=[GREYS.get(a, "#888888") for a in arms], edgecolor="black",
           yerr=[lo, hi], ecolor="black", capsize=4)
    ax.set_title(title, fontsize=10, loc="left", color="#111111")
    ax.set_ylabel(ylabel, color="#111111")
    ax.text(0.0, -0.22, note, transform=ax.transAxes, fontsize=7, color="#555555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return True


def make_charts(day: Path, out: Path, force=False) -> list:
    plt = _plt()
    if plt is None:
        return None
    runs = [r for r in sm.load_runs(day) if r["status"] == "ok"]
    out.mkdir(parents=True, exist_ok=True)
    made = []
    specs = [
        ("S1", "s1_added_p95", "S1 added latency p95", "ms", lambda r: r["probe"]["added_p95"]),
        ("S1", "s1_goodput", "S1 download goodput", "Mbps", lambda r: r["goodput"]),
        ("S2", "s2_settle", "S2 settle time after the drop", "s", lambda r: r["s2"]["settle_s"]),
        ("S3", "s3_game_p95", "S3 game added latency p95", "ms", lambda r: r["s3"]["game_p95"]),
        ("S3", "s3_jain", "S3 Jain fairness over TVs", "index", lambda r: r["s3"]["jain"]),
    ]
    for ldir, label in sm.LABEL_DIRS.items():
        lruns = [r for r in runs if r["ldir"] == ldir]
        for sc, name, title, unit, get in specs:
            rs = [r for r in lruns if r["scenario"] == sc]
            if not rs:
                continue
            per = {}
            for arm, g in sm.by_arm(rs).items():
                per[arm] = sm.agg([get(r) for r in g])
            path = out / f"{ldir}_{name}.png"
            if path.exists() and not force:
                continue
            n = sm.n_of(rs)
            if bar_chart(plt, path, f"{title} ({label})", unit, per,
                         f"{label}, N={n} runs per arm, median with min to max"):
                made.append(path)
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("day")
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    day = Path(a.day)
    if not day.is_dir():
        print(f"make_charts: {day} is not a folder", file=sys.stderr)
        return 2
    made = make_charts(day, Path(a.out) if a.out else day / "charts", a.force)
    if made is None:
        print("make_charts: matplotlib is not installed (pip install matplotlib)", file=sys.stderr)
        return 3
    print(f"wrote {len(made)} charts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
