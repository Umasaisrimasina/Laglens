#!/usr/bin/env python3
"""Post-verification stability of the shaped rate in one LagLens run (EMULATED, SMOKE ONLY).

Reads a run's decisions.jsonl and measures what the estimator did after the first kept
RATE_CUT in one direction: highest rate, number of upward rate events, time spent above
margin x the true ISP rate, and (if given) upward events after the load ended.

  stability.py DECISIONS.jsonl --isp-kbit 20000 [--dir down] [--end-ts T] [--load-end-ts T]
               [--margin 1.15] [--step-back-ts T --back-isp-kbit K [--regain-frac 0.8]]
               [--out stability.json]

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


def effective_rates(events, direction):
    """Rate timeline [(ts, old, new, source)] for one direction.

    Uses logged `rate` events (source defaults to "estimator"). For logs that lack them,
    each rate_cut action and each rollback verify gets a derived entry, unless a logged
    `rate` event with the same (action_id, source) exists.
    """
    covered, prev = set(), {}
    for e in events:
        if e.get("type") == "rate" and e.get("dir") == direction and e.get("action_id"):
            covered.add((e["action_id"], e.get("source", "estimator")))
    out, cur = [], None
    for e in events:
        t = e.get("type")
        if t == "rate" and e.get("dir") == direction:
            src = e.get("source", "estimator")
            if e.get("action_id") and src == "policy":
                prev[e["action_id"]] = e.get("old_kbit")
            out.append((e["ts"], e.get("old_kbit"), e.get("new_kbit"), src))
            cur = e.get("new_kbit")
        elif t == "action" and e.get("kind") == "rate_cut" \
                and e.get("params", {}).get("dir") == direction:
            if (e["id"], "policy") not in covered and e["params"].get("kbit") is not None:
                prev[e["id"]] = cur
                new = e["params"]["kbit"]
                out.append((e["ts"], cur, new, "policy"))
                cur = new
        elif t == "verify" and e.get("outcome") == "rollback" and e.get("action_id") in prev \
                and (e["action_id"], "rollback") not in covered:
            back = prev[e["action_id"]]
            if back is not None:
                out.append((e["ts"], cur, back, "rollback"))
                cur = back
    return out


def _rate_at(tl, ts, default=None):
    """Effective rate at ts: new of the last entry with entry ts <= ts, else the first old."""
    last = None
    for e in tl:
        if e[0] <= ts:
            last = e
        else:
            break
    if last is not None:
        return last[2]
    return tl[0][1] if tl and tl[0][1] is not None else default


def stability(events, isp_kbit, direction="down", end_ts=None, load_end_ts=None, margin=1.15,
              step_back_ts=None, back_isp_kbit=None, regain_frac=0.8):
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
    tl = sorted(effective_rates(events, direction), key=lambda x: x[0])
    cut_params = cuts[keep["action_id"]]["params"]
    default = cut_params.get("to_kbit") or cut_params.get("kbit")
    rate_keep = _rate_at(tl, t0, default)
    after = [e for e in tl if t0 < e[0] <= end]
    win_end = min(end, step_back_ts) if step_back_ts is not None else end
    win = [e for e in after if e[0] <= win_end]
    limit = isp_kbit * margin
    rate = rate_keep
    above_s, t, excursions, was_above = 0.0, t0, 0, rate > limit
    excursions += 1 if was_above else 0
    for e in win:
        if rate > limit:
            above_s += e[0] - t
        t, rate = e[0], e[2]
        now_above = rate > limit
        excursions += 1 if (now_above and not was_above) else 0
        was_above = now_above
    if rate > limit:
        above_s += max(win_end - t, 0.0)
    ups = [e for e in win if e[2] > e[1]]
    all_ups = [e for e in after if e[2] > e[1]]
    sources = {"estimator": 0, "policy": 0, "rollback": 0}
    for e in after:
        sources[e[3]] = sources.get(e[3], 0) + 1
    rep = {
        "keep_found": True, "dir": direction, "isp_kbit": isp_kbit, "margin": margin,
        "keep_ts": t0, "window_s": round(end - t0, 1),
        "rate_at_keep_kbit": rate_keep,
        "max_rate_kbit": max([e[2] for e in after] + [rate_keep or 0]),
        "rate_events": len(after), "upward_events": len(ups),
        "seconds_above_margin": round(above_s, 1), "excursions_above_margin": excursions,
        "final_rate_kbit": _rate_at(tl, end, rate_keep),
        "rate_sources": sources,
        "label": "EMULATED, SMOKE ONLY",
    }
    if load_end_ts is not None:
        rep["upward_events_after_load_end"] = sum(1 for e in all_ups if e[0] > load_end_ts)
    if step_back_ts is not None and back_isp_kbit is not None:
        target = round(back_isp_kbit * regain_frac)
        regain = next((e for e in tl if step_back_ts < e[0] <= end and e[2] >= target), None)
        post = [e for e in after if e[0] > step_back_ts]
        final = rep["final_rate_kbit"]
        rep.update({
            "step_back_ts": step_back_ts, "back_isp_kbit": back_isp_kbit,
            "rate_at_step_back_kbit": _rate_at(tl, step_back_ts, rate_keep),
            "regain_frac": regain_frac, "regain_target_kbit": target,
            "time_to_regain_s": round(regain[0] - step_back_ts, 1) if regain else None,
            "max_rate_after_step_back_kbit": max(e[2] for e in post) if post else None,
            "upward_events_after_step_back": sum(1 for e in post if e[2] > e[1]),
            "final_rate_vs_back_isp": round(final / back_isp_kbit, 3) if final is not None and back_isp_kbit else None,
        })
    elif step_back_ts is not None:
        rep["step_back_ts"] = step_back_ts
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("decisions")
    ap.add_argument("--isp-kbit", type=float, required=True)
    ap.add_argument("--dir", default="down", choices=("down", "up"))
    ap.add_argument("--end-ts", type=float)
    ap.add_argument("--load-end-ts", type=float)
    ap.add_argument("--margin", type=float, default=1.15)
    ap.add_argument("--step-back-ts", type=float)
    ap.add_argument("--back-isp-kbit", type=float)
    ap.add_argument("--regain-frac", type=float, default=0.8)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = stability(read_events(a.decisions), a.isp_kbit, a.dir, a.end_ts, a.load_end_ts, a.margin,
                    a.step_back_ts, a.back_isp_kbit, a.regain_frac)
    text = json.dumps(rep, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
