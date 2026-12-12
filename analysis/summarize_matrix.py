#!/usr/bin/env python3
"""Summarise a results/<date>/ tree into REPORT.md (spec 06 task 6, docs/04 sections 6-8).

  python3 analysis/summarize_matrix.py results/<date> [--out REPORT.md] [--ml-report FILE]

Standard library only. Reads, per run folder
  <day>/<emulated|real_home>/<scenario>/<arm>/run<k>/
      manifest.txt summary.json idle_rtt.txt load_rtt.txt download.json events.jsonl
      decisions.jsonl (laglens arm) game_rtt.txt tv_goodput.json (S3)
and optional day files data_usage.csv, skipped.txt, matrix_failures.txt.

Every number comes from those files. Missing inputs print "n/a"; nothing is invented.
EMULATED and REAL HOME results are never mixed in a table. Only runs with status=ok count
(a missing manifest is treated as ok so hand-made folders still work); the others are listed.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import math
import statistics
import sys
from pathlib import Path

LABEL_DIRS = {"emulated": "EMULATED", "real_home": "REAL HOME"}
ARM_ORDER = ["none", "none-AA", "static", "autorate", "laglens"]
PROBE_INTERVAL_S = 0.02        # ping -i 0.02: nominal only; used for the approximate index-based after_p95
SETTLE_MARGIN_MS = 30.0        # docs/04 section 6 (settle time)
SETTLE_HOLD_S = 5
STARVE_FRACTION = 0.05         # docs/04 section 6 (starvation)
LOCATOR_TOL_S = 3.0            # docs/04 section 3 (match within 3 s)
LOCATOR_WINDOW_S = 30.0        # how long after an injection a verdict still counts as the answer
TARGETS = {"S1_added_p95_ms": 30.0, "S1_goodput_ratio": 0.90, "S2_settle_s": 5.0,
           "S3_game_p95_ms": 30.0, "S3_jain": 0.9, "locator_f1": 0.8, "cpu_pct": 5.0}


# ---------------------------------------------------------------- small helpers

def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def read_floats(path):
    try:
        return [float(x) for x in Path(path).read_text().split()]
    except (OSError, ValueError):
        return []


def read_probe_ts(path):
    """load_rtt_ts.txt (runner, `ping -D`): first line `# start_epoch=<t>`, then
    `<recv_epoch> <icmp_seq> <rtt_ms>`. Returns [(t_send, rtt_ms)] in seconds since probe start
    (t_send = recv - rtt - start), or None when the file is missing or has no usable samples."""
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return None
    start, out = None, []
    for ln in lines:
        if ln.startswith("# start_epoch="):
            try:
                start = float(ln.split("=", 1)[1])
            except ValueError:
                return None
            continue
        parts = ln.split()
        if len(parts) != 3:
            continue
        try:
            recv, rtt = float(parts[0]), float(parts[2])
        except ValueError:
            continue
        out.append((recv - rtt / 1000.0, rtt))
    if start is None or not out:
        return None
    return sorted((t - start, r) for t, r in out)


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def read_jsonl(path):
    out = []
    try:
        for line in Path(path).read_text().splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def read_kv(path):
    d = {}
    try:
        for line in Path(path).read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    except OSError:
        pass
    return d


def jain(xs):
    xs = [x for x in xs if x is not None]
    if not xs or sum(x * x for x in xs) == 0:
        return None
    return sum(xs) ** 2 / (len(xs) * sum(x * x for x in xs))


def rate_to_kbit(text):
    t = str(text).strip().lower()
    for suffix, mult in (("gbit", 1_000_000), ("mbit", 1000), ("kbit", 1)):
        if t.endswith(suffix):
            try:
                return float(t[:-len(suffix)]) * mult
            except ValueError:
                return None
    return None


# ---------------------------------------------------------------- per-run metrics

def probe_metrics(run_dir: Path, summary: dict | None) -> dict:
    """Added latency percentiles, jitter, RPM from the raw probe files (docs/04 section 6)."""
    idle, load = read_floats(run_dir / "idle_rtt.txt"), read_floats(run_dir / "load_rtt.txt")
    m = {"added_p50": None, "added_p95": None, "added_p99": None, "jitter": None,
         "loss": None, "rpm": None}
    if idle and load:
        base = statistics.median(idle)
        for k, p in (("added_p50", 50), ("added_p95", 95), ("added_p99", 99)):
            m[k] = pct(load, p) - base
        m["rpm"] = 60000.0 / statistics.median(load) if statistics.median(load) > 0 else None
    elif summary:
        li = summary.get("latency_increase_under_load_ms_p95")
        m["added_p95"] = li
        m["rpm"] = None
    if len(load) > 1:
        m["jitter"] = sum(abs(b - a) for a, b in zip(load, load[1:])) / (len(load) - 1)
    elif summary:
        m["jitter"] = summary.get("jitter_ms_load")
    if summary and summary.get("loss_pct") is not None:
        m["loss"] = summary["loss_pct"]
    return m


def goodput(run_dir: Path, summary: dict | None):
    if summary and summary.get("download_goodput_mbps") is not None:
        return summary["download_goodput_mbps"]
    j = read_json(run_dir / "download.json")
    try:
        return j["end"]["sum_received"]["bits_per_second"] / 1e6
    except (TypeError, KeyError):
        return None


def event_time(events, op, kind="start"):
    for e in events:
        if e.get("event") == kind and e.get("op") == op:
            return e.get("t")
    return None


def s2_metrics(run_dir: Path, events, decisions, idle_median) -> dict:
    """Settle time, added p95 after the drop, estimator error (docs/04 section 6)."""
    out = {"settle_s": None, "after_p95": None, "est_err": None, "settle_basis": None}
    load = read_floats(run_dir / "load_rtt.txt")
    inj = sorted((e for e in events if e.get("event") == "inject"
                  and e.get("step", {}).get("action") == "step_rate"), key=lambda e: e["t_start"])
    probe_t = event_time(events, "probe")
    if not load or len(inj) < 1 or probe_t is None or idle_median is None:
        return out
    drop = inj[0]
    t_drop = drop["t_start"] - probe_t            # seconds into the probe file
    t_back = (inj[1]["t_start"] - probe_t) if len(inj) > 1 else len(load) * PROBE_INTERVAL_S

    def window(t0, t1):
        i0, i1 = int(t0 / PROBE_INTERVAL_S), int(t1 / PROBE_INTERVAL_S)
        return load[max(i0, 0):max(i1, 0)]

    limit = idle_median + SETTLE_MARGIN_MS
    samples = read_probe_ts(run_dir / "load_rtt_ts.txt")
    if samples is None:
        # No per-probe timestamps (runs recorded before `ping -D`): the sample index drifts from
        # time (lost probes, ping spacing 21 to 23 ms instead of 20), so no settle time is
        # reported. after_p95 stays index-based and is approximate.
        out["settle_basis"] = "index (unreliable)"
        after = window(t_drop, t_back)
        if after:
            out["after_p95"] = pct(after, 95) - idle_median
    else:
        out["settle_basis"] = "timestamps"
        if len(inj) < 2:
            t_back = samples[-1][0]

        def tw(t0, t1):
            return [r for ts, r in samples if t0 <= ts < t1]

        t, ok_since = t_drop, None
        while t + 1 <= t_back:
            w = tw(t, t + 1)
            good = bool(w) and pct(w, 95) <= limit
            if good and ok_since is None:
                ok_since = t
            if not good:
                ok_since = None
            # the hold must finish before the line is restored (t_back)
            if ok_since is not None and (t + 1 - ok_since) >= SETTLE_HOLD_S:
                out["settle_s"] = ok_since - t_drop
                break
            t += 1
        after = tw(t_drop, t_back)
        if after:
            out["after_p95"] = pct(after, 95) - idle_median
    true_kbit = rate_to_kbit(drop.get("step", {}).get("rate"))
    if true_kbit and decisions:
        t0 = decisions_t0(decisions, events)
        target = true_kbit * 0.9
        # the estimator's own rate changes (`rate` events) and policy rate cuts (`action`)
        lo = None if t0 is None else t0 + drop["t_start"]
        hi = None if t0 is None else t0 + (inj[1]["t_start"] if len(inj) > 1 else inj[0]["t_start"] + 60)
        changes = []
        for d in decisions:
            if d.get("dir", d.get("params", {}).get("dir")) != "down":
                continue
            if d.get("type") == "rate" and "new_kbit" in d:
                kbit = d["new_kbit"]
            elif d.get("type") == "action" and d.get("kind") == "rate_cut" \
                    and "kbit" in d.get("params", {}):
                kbit = d["params"]["kbit"]
            else:
                continue
            if lo is None or hi is None or lo <= d["ts"] <= hi:
                changes.append((d["ts"], kbit))
        if changes:
            last = max(changes)[1]
            out["est_err"] = abs(last - target) / target * 100.0
    return out


def decisions_t0(decisions, events):
    """Wall-clock time of run second 0. The daemon 'start' event is written just after the
    set_arm step begins (testbed.sh arm launches the daemon, then sleeps 5 s), so it is
    anchored on the set_arm *start* event; the error is the interpreter start-up time."""
    start = next((d for d in decisions if d.get("type") == "start"), None)
    t_arm = event_time(events, "set_arm", "start")
    if start is None or t_arm is None:
        return None
    return start["ts"] - t_arm


def stability(decisions) -> dict:
    out = {"rate_changes_per_min": None, "rollbacks_per_min": None, "flaps": None, "cpu_mean": None,
           "cpu_p95": None}
    if not decisions:
        return out
    ts = [d["ts"] for d in decisions if "ts" in d]
    minutes = (max(ts) - min(ts)) / 60.0 if len(ts) > 1 else 0
    # one change writes an `action` (rate_cut) and then a `rate` event from the enforcer;
    # count the enforcer's `rate` events only, so a change is counted once
    acts = [d for d in decisions if d.get("type") == "rate"]
    if minutes > 0:
        out["rate_changes_per_min"] = len(acts) / minutes
        rb = [d for d in decisions if d.get("type") == "verify" and d.get("outcome") == "rollback"]
        out["rollbacks_per_min"] = len(rb) / minutes
    verdicts = [d for d in decisions if d.get("type") == "verdict"]
    flaps = 0
    for a, b in zip(verdicts, verdicts[1:]):
        if a.get("kind") != b.get("kind") and b["ts"] - a["ts"] <= 10:
            flaps += 1
    out["flaps"] = flaps
    cpu = [d["cpu"] for d in decisions if d.get("type") in ("tick", "sample") and d.get("cpu") is not None]
    if cpu:
        out["cpu_mean"], out["cpu_p95"] = statistics.fmean(cpu), pct(cpu, 95)
    return out


def s3_metrics(run_dir: Path, idle_median) -> dict:
    out = {"game_p95": None, "tv": None, "jain": None, "starved": None}
    game = read_floats(run_dir / "game_rtt.txt")
    if game and idle_median is not None:
        out["game_p95"] = pct(game, 95) - idle_median
    tv = read_json(run_dir / "tv_goodput.json")
    if isinstance(tv, dict) and tv:
        vals = {k: float(v) for k, v in tv.items() if isinstance(v, (int, float))}
        if vals:
            out["tv"] = vals
            out["jain"] = jain(list(vals.values()))
            fair = sum(vals.values()) / len(vals)
            out["starved"] = any(v < STARVE_FRACTION * fair for v in vals.values())
    return out


def locator_scores(events, decisions) -> dict | None:
    """Precision/recall/F1 per verdict kind. A verdict is right if it has the injected kind and
    lands in [t_inject - 3 s, next injection or t_inject + 30 s]. Needs ground truth in
    events.jsonl and a decisions.jsonl whose daemon 'start' event anchors the clock."""
    truths = sorted((e for e in events if e.get("event") == "inject" and e.get("truth")),
                    key=lambda e: e["t_start"])
    if not truths or not decisions:
        return None
    t0 = decisions_t0(decisions, events)
    if t0 is None:
        return None
    verdicts = [(d["ts"] - t0, str(d.get("kind"))) for d in decisions
                if d.get("type") == "verdict" and str(d.get("kind")) not in ("NONE", "None")]
    all_inj = sorted(e["t_start"] for e in events if e.get("event") == "inject")
    per = {}

    def slot(kind):
        return per.setdefault(kind, {"tp": 0, "fp": 0, "fn": 0, "times": []})

    windows = []
    for e in truths:
        ts = e["t_start"]
        nxt = min([x for x in all_inj if x > ts], default=ts + LOCATOR_WINDOW_S)
        windows.append((e["truth"], ts - LOCATOR_TOL_S, min(nxt, ts + LOCATOR_WINDOW_S) + LOCATOR_TOL_S, ts))
    for kind, lo, hi, ts in windows:
        hits = sorted(t for t, k in verdicts if k == kind and lo <= t <= hi)
        if hits:
            slot(kind)["tp"] += 1
            slot(kind)["times"].append(max(hits[0] - ts, 0.0))
        else:
            slot(kind)["fn"] += 1
    for t, k in verdicts:
        if not any(k == kind and lo <= t <= hi for kind, lo, hi, _ in windows):
            slot(k)["fp"] += 1
    return per


# ---------------------------------------------------------------- loading

def load_runs(day: Path) -> list[dict]:
    runs = []
    for ldir in LABEL_DIRS:
        base = day / ldir
        if not base.is_dir():
            continue
        for rd in sorted(base.glob("*/*/run*")):
            if not rd.is_dir():
                continue
            scenario, arm = rd.parent.parent.name, rd.parent.name
            manifest = read_kv(rd / "manifest.txt")
            summary = read_json(rd / "summary.json")
            events = read_jsonl(rd / "events.jsonl")
            decisions = read_jsonl(rd / "decisions.jsonl")
            idle = read_floats(rd / "idle_rtt.txt")
            idle_med = statistics.median(idle) if idle else None
            m = {"dir": rd, "ldir": ldir, "scenario": scenario, "arm": arm, "run": rd.name,
                 "manifest": manifest, "status": manifest.get("status", "ok"),
                 "probe": probe_metrics(rd, summary), "goodput": goodput(rd, summary),
                 "idle_median": idle_med, "stab": stability(decisions)}
            if scenario.startswith("S2"):
                m["s2"] = s2_metrics(rd, events, decisions, idle_med)
            if scenario.startswith("S3"):
                m["s3"] = s3_metrics(rd, idle_med)
            if scenario == "F":
                m["loc"] = locator_scores(events, decisions)
            runs.append(m)
    return runs


# ---------------------------------------------------------------- formatting

def agg(values):
    v = [x for x in values if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return None
    return {"med": statistics.median(v), "min": min(v), "max": max(v), "n": len(v)}


def fmt(a, nd=1):
    if a is None:
        return "n/a"
    if a["n"] == 1:
        return f"{a['med']:.{nd}f}"
    return f"{a['med']:.{nd}f} [{a['min']:.{nd}f} to {a['max']:.{nd}f}]"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def arms_of(runs):
    arms = {r["arm"] for r in runs}
    return [a for a in ARM_ORDER if a in arms] + sorted(arms - set(ARM_ORDER))


def n_of(runs):
    return max((len(v) for v in by_arm(runs).values()), default=0)


def by_arm(runs):
    d = {}
    for r in runs:
        d.setdefault(r["arm"], []).append(r)
    return d


def pick(runs, scenario):
    return [r for r in runs if r["scenario"] == scenario and r["status"] == "ok"]


# ---------------------------------------------------------------- sections

def section_s1(runs, label, name="S1", title="ISO download during a call"):
    rs = pick(runs, name)
    if not rs:
        return [], {}
    arms = by_arm(rs)
    lines = [f"### {name} . {title} ({label}, 100/20 Mbps, base RTT 10 ms, N={n_of(rs)}, "
             "median [min to max])", ""]
    rows, meds = [], {}
    for arm in arms_of(rs):
        g = arms[arm]
        a = {k: agg([r["probe"][k] for r in g]) for k in ("added_p95", "added_p99", "jitter", "loss", "rpm")}
        gp = agg([r["goodput"] for r in g])
        meds[arm] = {"added_p95": a["added_p95"], "goodput": gp}
        rows.append([f"{arm} (n={len(g)})", fmt(a["added_p95"]), fmt(a["added_p99"]), fmt(a["jitter"]),
                     fmt(a["loss"]), fmt(gp), fmt(a["rpm"], 0)])
    lines += table(["Arm", "Added latency p95 (ms)", "p99", "Jitter (ms)", "Loss %", "Goodput (Mbps)",
                    "RPM (simplified)"], rows)
    return lines + [""], meds


def section_s2(runs, label):
    rs = pick(runs, "S2")
    if not rs:
        return [], {}
    arms = by_arm(rs)
    lines = [f"### S2 . 100 to 20 Mbps drop ({label}, N={n_of(rs)}, median [min to max])", ""]
    rows, meds = [], {}
    for arm in arms_of(rs):
        g = arms[arm]
        timed = [r for r in g if r["s2"].get("settle_basis") == "timestamps"]
        settle = agg([r["s2"]["settle_s"] for r in timed])
        unsettled = sum(1 for r in timed if r["s2"]["settle_s"] is None)
        untimed = len(g) - len(timed)
        after = agg([r["s2"]["after_p95"] for r in g])
        err = agg([r["s2"]["est_err"] for r in g])
        rc = agg([r["stab"]["rate_changes_per_min"] for r in g])
        meds[arm] = {"settle": settle, "after": after}
        if not timed:
            cell = "n/a (no probe timestamps)"
        else:
            cell = fmt(settle) + (f" ({unsettled} never settled)" if unsettled else "")
            if untimed:
                cell += f" ({untimed} run(s) without timestamps excluded)"
        rows.append([f"{arm} (n={len(g)})", cell, fmt(after), fmt(err), fmt(rc)])
    lines += table(["Arm", "Settle time (s)", "Added latency p95 after drop (ms)",
                    "Estimator error %", "Rate changes/min"], rows)
    lines += ["", "Settle time needs per-probe timestamps (`ping -D`, load_rtt_ts.txt). Runs recorded "
              "before that converted the sample index to time, which drifts with lost probes and "
              "ping's real spacing (about 22 ms, not 20 ms): a static arm's earlier 21 s was the "
              "line returning to 100 Mbps at t=40 s, not settling, and a laglens 0.0 s put its "
              "roughly 1 s spike before the computed drop. Those runs show n/a, and their "
              "added latency after the drop is approximate (index-based)."]
    return lines + [""], meds


def section_s3(runs, label):
    rs = pick(runs, "S3")
    if not rs:
        return [], {}
    arms = by_arm(rs)
    lines = [f"### S3 . 3 TVs + game ({label}, N={n_of(rs)}, median [min to max])", ""]
    rows, meds = [], {}
    for arm in arms_of(rs):
        g = arms[arm]
        game = agg([r["s3"]["game_p95"] for r in g])
        jn = agg([r["s3"]["jain"] for r in g])
        names = sorted({k for r in g if r["s3"]["tv"] for k in r["s3"]["tv"]})
        tv = ", ".join(f"{k}: {fmt(agg([r['s3']['tv'][k] for r in g if r['s3']['tv'] and k in r['s3']['tv']]))}"
                       for k in names) or "n/a"
        starved = [r["s3"]["starved"] for r in g if r["s3"]["starved"] is not None]
        sv = "n/a" if not starved else (f"YES ({sum(starved)} of {len(starved)} runs)" if any(starved) else "no")
        meds[arm] = {"game": game, "jain": jn, "starved": any(starved) if starved else None}
        rows.append([f"{arm} (n={len(g)})", fmt(game), tv, fmt(jn, 3), sv])
    lines += table(["Arm", "Game added latency p95 (ms)", "TV goodput each (Mbps)", "Jain", "Starvation?"], rows)
    lines += ["", "Starvation here means any TV below 5% of the mean TV goodput over the whole run "
              "(the 5 s duration rule needs per-second goodput, which the run files do not hold)."]
    return lines + [""], meds


def section_locator(runs, label):
    rs = [r for r in pick(runs, "F") if r.get("loc")]
    if not rs:
        return [], {}
    lines = [f"### Locator fault bench ({label}, N={len(rs)} runs, laglens arm only)", ""]
    tot = {}
    for r in rs:
        for kind, c in r["loc"].items():
            t = tot.setdefault(kind, {"tp": 0, "fp": 0, "fn": 0, "times": []})
            for k in ("tp", "fp", "fn"):
                t[k] += c[k]
            t["times"] += c["times"]
    rows, f1s = [], {}
    for kind in sorted(tot):
        t = tot[kind]
        p = t["tp"] / (t["tp"] + t["fp"]) if t["tp"] + t["fp"] else None
        rc = t["tp"] / (t["tp"] + t["fn"]) if t["tp"] + t["fn"] else None
        f1 = 2 * p * rc / (p + rc) if p and rc else (0.0 if p is not None and rc is not None else None)
        f1s[kind] = f1
        tt = statistics.median(t["times"]) if t["times"] else None
        rows.append([kind, "n/a" if p is None else f"{p:.2f}", "n/a" if rc is None else f"{rc:.2f}",
                     "n/a" if f1 is None else f"{f1:.2f}", "n/a" if tt is None else f"{tt:.1f} s"])
    lines += table(["Verdict", "Precision", "Recall", "F1", "Median time to verdict"], rows)
    lines += ["", f"A verdict counts if it has the injected kind and arrives from {LOCATOR_TOL_S:.0f} s before "
              f"the injection to {LOCATOR_WINDOW_S:.0f} s after it (or the next injection). The clock anchor is the "
              "daemon start event, so alignment is approximate."]
    return lines + [""], f1s


def section_cpu(runs):
    rows = []
    for ldir, label in LABEL_DIRS.items():
        for sc in sorted({r["scenario"] for r in runs if r["ldir"] == ldir}):
            g = [r for r in runs if r["ldir"] == ldir and r["scenario"] == sc and r["arm"] == "laglens"
                 and r["status"] == "ok" and r["stab"]["cpu_mean"] is not None]
            if g:
                rows.append([label, sc, fmt(agg([r["stab"]["cpu_mean"] for r in g]), 2),
                             fmt(agg([r["stab"]["cpu_p95"] for r in g]), 2), len(g)])
    if not rows:
        return ["### CPU", "", "n/a: no laglens run with CPU samples in decisions.jsonl.", ""], None
    cpu = max(float(r[2].split()[0]) for r in rows)
    return (["### CPU (LagLens process, 1 core = 100%)", ""]
            + table(["Label", "Scenario", "CPU % mean", "CPU % p95 of samples", "N runs"], rows) + [""], cpu)


def section_real(runs):
    rs = [r for r in runs if r["ldir"] == "real_home" and r["status"] == "ok"]
    if not rs:
        return ["## REAL HOME", "", "No REAL HOME runs in this folder.", ""]
    rows = []
    groups = {}
    for r in rs:
        groups.setdefault((r["scenario"], r["arm"]), []).append(r)
    for (sc, arm), g in sorted(groups.items()):
        sims = {r["manifest"].get("data_sim") for r in g} - {None}
        wan = ("SIM " + "/".join(sorted(sims))) if sims else "fibre or not recorded"
        cum = [float(r["manifest"]["data_cumulative_mb"]) for r in g if r["manifest"].get("data_cumulative_mb")]
        rows.append([sc, arm, wan, fmt(agg([r["probe"]["added_p95"] for r in g])),
                     fmt(agg([r["goodput"] for r in g])), len(g),
                     f"{max(cum):.0f}" if cum else "n/a"])
    return (["## REAL HOME (separate from the EMULATED tables)", ""]
            + table(["Scenario", "Arm", "WAN (fibre/SIM)", "Added latency p95 (ms)", "Goodput (Mbps)", "N",
                     "Data used (MB, cumulative per SIM)"], rows) + [""])


def not_favouring(runs, s1, s2, s3, f1s, cpu):
    """Targets missed and comparisons where laglens is not better (docs/04 section 8)."""
    out = []

    def worse(metric_name, lag, other, other_name, lower_is_better=True):
        if lag is None or other is None:
            return
        bad = lag["med"] > other["med"] if lower_is_better else lag["med"] < other["med"]
        if bad:
            out.append(f"{metric_name}: laglens median {lag['med']:.1f} is worse than {other_name} "
                       f"{other['med']:.1f}.")
        elif lag["max"] >= other["min"] if lower_is_better else lag["min"] <= other["max"]:
            out.append(f"{metric_name}: laglens vs {other_name} ranges overlap "
                       f"(laglens {lag['min']:.1f} to {lag['max']:.1f}, {other_name} "
                       f"{other['min']:.1f} to {other['max']:.1f}); the median gap is within run-to-run spread.")

    lag = s1.get("laglens")
    if lag:
        for arm in ("none", "static", "autorate"):
            if arm in s1:
                worse("S1 added latency p95 (ms)", lag["added_p95"], s1[arm]["added_p95"], arm)
        if lag["added_p95"] and lag["added_p95"]["med"] >= TARGETS["S1_added_p95_ms"]:
            out.append(f"S1: added latency p95 {lag['added_p95']['med']:.1f} ms misses the target "
                       f"< {TARGETS['S1_added_p95_ms']:.0f} ms.")
        if "none" in s1 and lag["goodput"] and s1["none"]["goodput"]:
            ratio = lag["goodput"]["med"] / s1["none"]["goodput"]["med"]
            if ratio < TARGETS["S1_goodput_ratio"]:
                out.append(f"S1: goodput is {ratio * 100:.0f}% of none, below the {TARGETS['S1_goodput_ratio'] * 100:.0f}% target.")
    lag = s2.get("laglens")
    if lag:
        for arm in ("none", "static", "autorate"):
            if arm in s2:
                worse("S2 settle time (s)", lag["settle"], s2[arm]["settle"], arm)
        if lag["settle"] and lag["settle"]["med"] >= TARGETS["S2_settle_s"]:
            out.append(f"S2: settle {lag['settle']['med']:.1f} s misses the target < {TARGETS['S2_settle_s']:.0f} s.")
    lag = s3.get("laglens")
    if lag:
        if lag["game"] and lag["game"]["med"] >= TARGETS["S3_game_p95_ms"]:
            out.append(f"S3: game added latency p95 {lag['game']['med']:.1f} ms misses < {TARGETS['S3_game_p95_ms']:.0f} ms.")
        if lag["jain"] and lag["jain"]["med"] < TARGETS["S3_jain"]:
            out.append(f"S3: Jain {lag['jain']['med']:.3f} is below {TARGETS['S3_jain']}.")
        if lag["starved"]:
            out.append("S3: starvation detected on at least one run.")
        for arm in ("none", "static"):
            if arm in s3:
                worse("S3 game added latency p95 (ms)", lag["game"], s3[arm]["game"], arm)
    for kind, f1 in (f1s or {}).items():
        if f1 is not None and f1 < TARGETS["locator_f1"]:
            out.append(f"Locator: F1 for {kind} is {f1:.2f}, below {TARGETS['locator_f1']}.")
    if cpu is not None and cpu >= TARGETS["cpu_pct"]:
        out.append(f"CPU: mean {cpu:.2f}% of one core is not below the {TARGETS['cpu_pct']:.0f}% target.")
    return out


# ---------------------------------------------------------------- report

def build_report(day: Path, ml_report: Path | None = None) -> str:
    runs = load_runs(day)
    L = [f"# Results report: {day.name}", "",
         f"Generated {_dt.datetime.now().isoformat(timespec='seconds')} by analysis/summarize_matrix.py. "
         "Every number below is computed from the run folders; n/a means the input was missing.", ""]
    if not runs:
        L += ["No run folders found (expected <day>/emulated|real_home/<scenario>/<arm>/run<k>/).", ""]
    bad = [r for r in runs if r["status"] != "ok"]
    s1m = s2m = s3m = {}
    f1s, cpu = {}, None
    em = [r for r in runs if r["ldir"] == "emulated"]
    if em:
        kernels = sorted({r["manifest"].get("kernel", "unknown") for r in em})
        L += ["## EMULATED (network namespaces on one Linux machine)", "",
              f"Kernel: {', '.join(kernels)}. Limitation: the lab runs inside a VM, so VM timing noise applies "
              "to every latency number. Added latency = probe RTT under load minus the median idle RTT "
              "of the same run.", ""]
        lines, s1m = section_s1(em, "EMULATED")
        L += lines
        lines, _ = section_s1(em, "EMULATED", "S1v6", "ISO download during a call over IPv6")
        L += lines
        lines, s2m = section_s2(em, "EMULATED")
        L += lines
        lines, s3m = section_s3(em, "EMULATED")
        L += lines
        lines, f1s = section_locator(em, "EMULATED")
        L += lines
        lines, cpu = section_cpu(runs)
        L += lines
    else:
        lines, cpu = section_cpu(runs)
    L += section_real(runs)
    L += ["### Classifier (held-out sessions)", ""]
    if ml_report and ml_report.is_file():
        L += [ml_report.read_text().rstrip(), ""]
    else:
        L += ["n/a: no classifier report given (run `python3 -m ml.evaluate`, then pass --ml-report).", ""]
    L += ["## Skipped, failed and future work", ""]
    rows = []
    for line in _lines(day / "skipped.txt"):
        item, _, reason = line.partition("|")
        rows.append([item.strip(), reason.strip()])
    for r in bad:
        rows.append([f"{r['ldir']}/{r['scenario']}/{r['arm']}/{r['run']} ({r['status']})",
                     r["manifest"].get("error", "no reason recorded")])
    for item, counts in unequal_n(runs):
        rows.append([item, "unequal N across arms (" + ", ".join(f"{a}={n}" for a, n in counts)
                     + "): the comparison is not paired"])
    for line in _lines(day / "matrix_failures.txt"):
        rows.append(["matrix: " + line.split(":")[0], line])
    L += table(["Item", "Reason"], rows) if rows else ["Nothing skipped or failed in this folder."]
    L += ["", "## Results that do not favour us", ""]
    nf = not_favouring(runs, s1m, s2m, s3m, f1s, cpu)
    if nf:
        L += [f"- {x}" for x in nf]
    elif not any(a == "laglens" for r in runs for a in [r["arm"]]):
        L += ["No laglens runs in this folder, so no comparison was possible."]
    else:
        L += ["None found by the automatic checks (targets in docs/04 section 8 and laglens vs other arms). "
              "Read the tables above before claiming this."]
    L += [""]
    return "\n".join(L)


def unequal_n(runs):
    """(label/scenario, [(arm, n_ok)]) for every scenario whose arms have different ok counts."""
    per = {}
    for r in runs:
        if r["status"] == "ok":
            per.setdefault((r["ldir"], r["scenario"]), {}).setdefault(r["arm"], 0)
            per[(r["ldir"], r["scenario"])][r["arm"]] += 1
    out = []
    for (ldir, sc), arms in sorted(per.items()):
        # an arm with no ok run at all counts as 0 if some other arm of the scenario has runs
        names = {r["arm"] for r in runs if (r["ldir"], r["scenario"]) == (ldir, sc)}
        counts = [(a, arms.get(a, 0)) for a in ARM_ORDER if a in names]
        if len({n for _, n in counts}) > 1:
            out.append((f"{ldir}/{sc}", counts))
    return out


def _lines(path):
    try:
        return [l.strip() for l in Path(path).read_text().splitlines() if l.strip()]
    except OSError:
        return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("day", help="results/<date> folder")
    ap.add_argument("--out", help="output file (default <day>/REPORT.md)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing report")
    ap.add_argument("--ml-report", help="markdown from `python3 -m ml.evaluate` to include")
    a = ap.parse_args(argv)
    day = Path(a.day)
    if not day.is_dir():
        print(f"summarize_matrix: {day} is not a folder", file=sys.stderr)
        return 2
    out = Path(a.out) if a.out else day / "REPORT.md"
    if out.exists() and not a.force:
        print(f"summarize_matrix: {out} exists; use --force to overwrite or --out NEW.md",
              file=sys.stderr)
        return 2
    out.write_text(build_report(day, Path(a.ml_report) if a.ml_report else None))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
