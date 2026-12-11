#!/usr/bin/env python3
"""Post-verification stability of the shaped rate in one LagLens run (EMULATED, SMOKE ONLY).

Reads a run's decisions.jsonl and measures what the estimator did after the first kept
RATE_CUT in one direction: highest rate, number of upward rate events, time spent above
margin x the true ISP rate, and (if given) upward events after the load ended.

  stability.py DECISIONS.jsonl --isp-kbit 20000 [--dir down] [--end-ts T] [--load-end-ts T]
               [--margin 1.15] [--out stability.json]

The ISP rate is an input (the experiment script derives it from STEP_TO); nothing is hardcoded.
"""
import argparse
import json
import sys
from pathlib import Path


def read_events(path):
    out = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def stability(events, isp_kbit, direction="down", end_ts=None, load_end_ts=None, margin=1.15):
    cuts = {e["id"]: e for e in events
            if e.get("type") == "action" and e.get("kind") == "rate_cut"
            and e.get("params", {}).get("dir") == direction}
    keep = next((e for e in events if e.get("type") == "verify" and e.get("outcome") == "keep"
                 and e.get("action_id") in cuts), None)
    if keep is None:
        return {"keep_found": False, "dir": direction, "isp_kbit": isp_kbit,
                "label": "EMULATED, SMOKE ONLY"}
    t0 = keep["ts"]
    end = end_ts if end_ts is not None else max(e["ts"] for e in events)
    rates = [e for e in events if e.get("type") == "rate" and e.get("dir") == direction]
    before = [e for e in rates if e["ts"] <= t0]
    rate = before[-1]["new_kbit"] if before else (
        cuts[keep["action_id"]]["params"].get("to_kbit") or cuts[keep["action_id"]]["params"].get("kbit"))
    after = [e for e in rates if t0 < e["ts"] <= end]
    limit = isp_kbit * margin
    above_s, t, excursions, was_above = 0.0, t0, 0, rate > limit
    excursions += 1 if was_above else 0
    for e in after:
        if rate > limit:
            above_s += e["ts"] - t
        t, rate = e["ts"], e["new_kbit"]
        now_above = rate > limit
        excursions += 1 if (now_above and not was_above) else 0
        was_above = now_above
    if rate > limit:
        above_s += end - t
    ups = [e for e in after if e["new_kbit"] > e["old_kbit"]]
    rep = {
        "keep_found": True, "dir": direction, "isp_kbit": isp_kbit, "margin": margin,
        "keep_ts": t0, "window_s": round(end - t0, 1),
        "rate_at_keep_kbit": before[-1]["new_kbit"] if before else None,
        "max_rate_kbit": max([e["new_kbit"] for e in after] + [before[-1]["new_kbit"] if before else 0]),
        "rate_events": len(after), "upward_events": len(ups),
        "seconds_above_margin": round(above_s, 1), "excursions_above_margin": excursions,
        "final_rate_kbit": after[-1]["new_kbit"] if after else (before[-1]["new_kbit"] if before else None),
        "label": "EMULATED, SMOKE ONLY",
    }
    if load_end_ts is not None:
        rep["upward_events_after_load_end"] = sum(1 for e in ups if e["ts"] > load_end_ts)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("decisions")
    ap.add_argument("--isp-kbit", type=float, required=True)
    ap.add_argument("--dir", default="down", choices=("down", "up"))
    ap.add_argument("--end-ts", type=float)
    ap.add_argument("--load-end-ts", type=float)
    ap.add_argument("--margin", type=float, default=1.15)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = stability(read_events(a.decisions), a.isp_kbit, a.dir, a.end_ts, a.load_end_ts, a.margin)
    text = json.dumps(rep, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
