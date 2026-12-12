#!/usr/bin/env python3
"""Post-verification stability of the shaped rate in one LagLens run (EMULATED, SMOKE ONLY).

Reads a run's decisions.jsonl and measures what the estimator did after the shaped rate
settled in one direction: highest rate, number of upward rate events, time spent above
margin x the true ISP rate, and (if given) upward events after the load ended.

  stability.py DECISIONS.jsonl --isp-kbit 20000 [--dir down] [--end-ts T] [--load-end-ts T]
               [--margin 1.15] [--step-ts T] [--step-back-ts T --back-isp-kbit K
               [--regain-frac 0.8]] [--cap-kbit C] [--out stability.json]

The ISP rate is an input (the experiment script derives it from STEP_TO); nothing is hardcoded.

Anchor precedence: the window starts at an anchor timestamp chosen by precedence and reported
as anchor_kind. keep_found is an independent boolean (True only for case 1):
  1. kept_policy_cut: the first kept policy RATE_CUT in the direction (keep_found True);
  2. estimator_settled: else the first estimator `rate` event in the direction at or below
     isp_kbit x margin whose ts is after --step-ts (needs --step-ts);
  3. step: else --step-ts itself (needs --step-ts);
  4. start: else the run start (the first event ts, or 0 when there are no events).
Only the WINDOWED fields depend on the anchor. The *_total and recovery/regain fields are
ALWAYS computed so a run with no kept policy cut (the estimator absorbed the congestion) still
reports whole-run and recovery numbers.

Window: upward_events, max_rate_kbit, rate_events, rate_sources, seconds_above_margin,
excursions_above_margin, window_s, rate_at_window_end_kbit, policy_cuts_after_estimator_cut and
policy_suppressed all use ONE window (anchor_ts, window_end_ts], window_end_ts =
min(end, step_back_ts) if a step-back is given, else end. Whole-run values are in the *_total
fields (rate_events_total, max_rate_kbit_total, upward_events_total, window_s_total =
end - anchor_ts, rate_sources_total, policy_cuts_after_estimator_cut_total). final_rate_kbit is
the END-OF-RUN rate; rate_at_window_end_kbit is the rate at window_end_ts. rate_at_anchor_kbit
is the rate at the anchor; rate_at_keep_kbit is kept as an alias for backward compatibility.
policy_cuts_after_estimator_cut counts policy rate events with an estimator rate event for the
same wan and direction in [policy_ts - 2.0, policy_ts] (a missing wan matches).
--cap-kbit is the estimator ceiling (line x shape_frac); when given, the regain target is
round(min(back_isp_kbit, cap_kbit) x regain_frac) and final_rate_vs_cap is reported.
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
    """Rate timeline [(ts, old, new, source, wan)] for one direction (wan None if not logged).

    Uses logged `rate` events (source defaults to "estimator"). For logs that lack them,
    each rate_cut action and each rollback verify gets a derived entry, unless a logged
    `rate` event with the same (action_id, source) exists.
    """
    covered, prev, prev_wan = set(), {}, {}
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
            out.append((e["ts"], e.get("old_kbit"), e.get("new_kbit"), src, e.get("wan")))
            if e.get("action_id") and src == "policy":
                prev_wan[e["action_id"]] = e.get("wan")
            cur = e.get("new_kbit")
        elif t == "action" and e.get("kind") == "rate_cut" \
                and e.get("params", {}).get("dir") == direction:
            if (e["id"], "policy") not in covered and e["params"].get("kbit") is not None:
                prev[e["id"]] = cur
                prev_wan[e["id"]] = e["params"].get("wan")
                new = e["params"]["kbit"]
                out.append((e["ts"], cur, new, "policy", e["params"].get("wan")))
                cur = new
        elif t == "verify" and e.get("outcome") == "rollback" and e.get("action_id") in prev \
                and (e["action_id"], "rollback") not in covered:
            back = prev[e["action_id"]]
            if back is not None:
                out.append((e["ts"], cur, back, "rollback", prev_wan.get(e["action_id"])))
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
              step_back_ts=None, back_isp_kbit=None, regain_frac=0.8, cap_kbit=None, step_ts=None):
    cuts = {e["id"]: e for e in events
            if e.get("type") == "action" and e.get("kind") == "rate_cut"
            and e.get("params", {}).get("dir") == direction}
    keep = next((e for e in events if e.get("type") == "verify" and e.get("outcome") == "keep"
                 and e.get("action_id") in cuts), None)
    tl = sorted(effective_rates(events, direction), key=lambda x: x[0])
    limit = isp_kbit * margin
    end = end_ts if end_ts is not None else (max(e["ts"] for e in events) if events else None)

    # Choose the window anchor by precedence; keep_found is True only for a kept policy cut.
    if keep is not None:
        keep_found, anchor_kind, t0 = True, "kept_policy_cut", keep["ts"]
        cut_params = cuts[keep["action_id"]]["params"]
        default = cut_params.get("to_kbit") or cut_params.get("kbit")
    else:
        keep_found, default = False, None
        settle = None
        if step_ts is not None:
            settle = next((e for e in tl if e[3] == "estimator" and e[0] > step_ts
                           and e[2] is not None and e[2] <= limit), None)
        if settle is not None:
            anchor_kind, t0 = "estimator_settled", settle[0]
        elif step_ts is not None:
            anchor_kind, t0 = "step", step_ts
        else:
            anchor_kind = "start"
            t0 = min((e["ts"] for e in events if e.get("ts") is not None), default=0)
    if end is None:
        end = t0

    def above(v):
        return v is not None and v > limit

    rate_keep = _rate_at(tl, t0, default)
    after = [e for e in tl if t0 < e[0] <= end]
    win_end = max(t0, min(end, step_back_ts)) if step_back_ts is not None else end   # never before the anchor
    win = [e for e in after if e[0] <= win_end]
    rate = rate_keep
    above_s, t, excursions, was_above = 0.0, t0, 0, above(rate)
    excursions += 1 if was_above else 0
    for e in win:
        if above(rate):
            above_s += e[0] - t
        t, rate = e[0], e[2]
        now_above = above(rate)
        excursions += 1 if (now_above and not was_above) else 0
        was_above = now_above
    if above(rate):
        above_s += max(win_end - t, 0.0)
    ups = [e for e in win if e[2] > e[1]]
    all_ups = [e for e in after if e[2] > e[1]]

    def count_sources(rows):
        src = {"estimator": 0, "policy": 0, "rollback": 0}
        for e in rows:
            src[e[3]] = src.get(e[3], 0) + 1
        return src

    def policy_after_estimator(rows):
        n = 0
        for p in rows:
            if p[3] != "policy":
                continue
            if any(q[3] == "estimator" and q[2] < q[1] and p[0] - 2.0 - 1e-6 <= q[0] <= p[0]
                   and (p[4] is None or q[4] is None or p[4] == q[4]) for q in tl):
                n += 1
        return n

    suppressed = [e for e in events if e.get("type") == "suppressed" and e.get("dir") == direction
                  and t0 < e["ts"] <= win_end]
    rep = {
        "keep_found": keep_found, "anchor_kind": anchor_kind,
        "dir": direction, "isp_kbit": isp_kbit, "margin": margin,
        "anchor_ts": t0, "keep_ts": t0, "window_end_ts": win_end,
        "window_s": round(max(win_end - t0, 0.0), 1), "window_s_total": round(end - t0, 1),
        "rate_at_anchor_kbit": rate_keep, "rate_at_keep_kbit": rate_keep,
        "max_rate_kbit": max([e[2] for e in win if e[2] is not None] + [rate_keep or 0]),
        "max_rate_kbit_total": max([e[2] for e in after if e[2] is not None] + [rate_keep or 0]),
        "rate_events": len(win), "rate_events_total": len(after),
        "upward_events": len(ups), "upward_events_total": len(all_ups),
        "seconds_above_margin": round(above_s, 1), "excursions_above_margin": excursions,
        # end-of-run value (not the window end); see rate_at_window_end_kbit
        "final_rate_kbit": _rate_at(tl, end, rate_keep),
        "rate_at_window_end_kbit": _rate_at(tl, win_end, rate_keep),
        "rate_sources": count_sources(win), "rate_sources_total": count_sources(after),
        "policy_cuts_after_estimator_cut": policy_after_estimator(win),
        "policy_cuts_after_estimator_cut_total": policy_after_estimator(after),
        "policy_suppressed": len(suppressed),
        "label": "EMULATED, SMOKE ONLY",
    }
    if load_end_ts is not None:
        rep["upward_events_after_load_end"] = sum(1 for e in all_ups if e[0] > load_end_ts)
    if step_back_ts is not None and back_isp_kbit is not None:
        reach = min(back_isp_kbit, cap_kbit) if cap_kbit is not None else back_isp_kbit
        target = round(reach * regain_frac)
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
        if cap_kbit is not None:
            rep["cap_kbit"] = cap_kbit
            rep["final_rate_vs_cap"] = round(final / cap_kbit, 3) if final is not None and cap_kbit else None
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
    ap.add_argument("--step-ts", type=float)
    ap.add_argument("--step-back-ts", type=float)
    ap.add_argument("--back-isp-kbit", type=float)
    ap.add_argument("--regain-frac", type=float, default=0.8)
    ap.add_argument("--cap-kbit", type=float)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = stability(read_events(a.decisions), a.isp_kbit, a.dir, a.end_ts, a.load_end_ts, a.margin,
                    a.step_back_ts, a.back_isp_kbit, a.regain_frac, a.cap_kbit, a.step_ts)
    text = json.dumps(rep, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
