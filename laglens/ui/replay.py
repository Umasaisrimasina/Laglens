"""Replay mode: show a recorded decisions.jsonl on the dashboard without root (spec 05 task 2)."""
from __future__ import annotations

import json
import threading
import time


class ListLog:
    """Read-only stand-in for DecisionLog holding events from a file."""

    path = ""

    def __init__(self, events):
        self.events = list(events)

    def tail(self, n=50):
        return self.events[-n:] if n > 0 else []

    def since(self, ts):
        return [e for e in self.events if e["ts"] > ts]

    def write(self, type, **fields):
        return {"type": type, **fields}


class ReplayState:
    """Has a prebuilt `view` in the /api/state shape."""

    def __init__(self, view):
        self.view = view


def load_events(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("ts"), (int, float)) and "type" in e:
                out.append(e)
    return out


def build_view(events):
    """Fold log events into the final /api/state view."""
    level, phase, ts, cpu = "", "RUN", 0.0, 0.0
    wans, queues, classes = {}, [], {}
    verdict = {"kind": "NONE", "target": "", "confidence": 0, "metric_ms": 0}
    actions = {}
    rates = {}
    for e in events:
        ts = e["ts"]
        t = e["type"]
        if t == "start":
            level = e.get("level", "")
        elif t in ("tick", "sample"):     # the daemon writes `tick`; `sample` is the older name
            cpu = e.get("cpu", 0.0)
            for wn, dirs in (e.get("rates") or {}).items():
                for dn, kb in dirs.items():
                    rates[(wn, dn)] = kb
            classes = e.get("classes", {})
            for n, w in e.get("wans", {}).items():
                wans[n] = {"name": n, "rx_mbps": w.get("rx_mbps", 0), "tx_mbps": w.get("tx_mbps", 0),
                           "rtt_ms": w.get("rtt_ms"), "jitter_ms": 0,
                           "loss_pct": round(w.get("loss", 0) * 100, 1), "down_kbit": 0, "up_kbit": 0}
            queues = [{"iface": i, "tin": tin, "avg_delay_ms": d, "peak_delay_ms": d,
                       "backlog_kb": 0, "drops": 0}
                      for i, tins in e.get("queues", {}).items() for tin, d in tins.items()]
        elif t == "verdict":
            verdict = {"kind": e.get("kind", "NONE"), "wan": e.get("wan", ""),
                       "target": e.get("target", ""), "confidence": e.get("confidence", 0),
                       "metric_ms": e.get("metric_ms", 0)}
        elif t == "action":
            p = e.get("params", {})
            actions[e["id"]] = {"id": e["id"], "kind": e.get("kind", ""), "ts": e["ts"],
                                "target": p.get("ip") or p.get("wan") or "",
                                "ttl_s": e.get("ttl_s", 0), "state": "VERIFYING"
                                if e.get("kind") not in ("boost", "mark") else "ACTIVE"}
            if e.get("kind") == "rate_cut":
                rates[(p.get("wan"), p.get("dir"))] = p.get("kbit", p.get("to_kbit", 0))
        elif t == "rate":
            rates[(e.get("wan"), e.get("dir"))] = e.get("new_kbit", 0)
        elif t == "verify":
            a = actions.get(e.get("action_id"))
            if a:
                a["state"] = "ROLLED BACK" if e.get("outcome") == "rollback" else "KEPT"
                if e.get("outcome") == "rollback":
                    a["gone"] = True
        elif t == "expire":
            actions.pop(e.get("id"), None)
        elif t == "safe_mode":
            phase = "SAFE"
            actions = {}
        elif t == "stop":
            phase = "EXIT"
    for (wan, d), kbit in rates.items():
        if wan in wans:
            wans[wan]["down_kbit" if d == "down" else "up_kbit"] = kbit
    shown, boosts = [], []
    for a in actions.values():
        left = max(0, round(a["ts"] + a["ttl_s"] - ts)) if a["ttl_s"] else None
        shown.append({"id": a["id"], "kind": a["kind"], "target": a["target"], "ttl_s": a["ttl_s"],
                      "state": a["state"], "expires_in_s": left})
        if a["kind"] == "boost" and left:
            boosts.append({"id": a["id"], "ip": a["target"], "expires_in_s": left})
    return {"ts": ts, "phase": phase, "level": level, "safe_mode": phase == "SAFE",
            "wans": list(wans.values()),
            "devices": [],
            "queues": queues, "fairness": {"jain_hosts_down": 1.0}, "verdict": verdict,
            "actions_active": shown, "boosts": boosts, "reports": [], "cpu_percent": cpu,
            "classes": classes, "replay": True}


def make_replay_server(path, host="127.0.0.1", port=8080, out=print):
    from laglens.ui import server
    events = load_events(path)
    log = ListLog(events)
    return server.make_server(ReplayState(build_view(events)), log, None, host, port, "",
                              read_only=True, out=out)


def run(path, host="127.0.0.1", port=8080, seconds=None, out=print):
    from laglens.ui.server import ServerError
    try:
        srv = make_replay_server(path, host, port, out)
    except (OSError, ValueError, ServerError) as e:
        out(f"laglens: replay failed: {e}")
        return 2
    out(f"laglens: replay of {path} at http://{srv.server_address[0]}:{srv.server_address[1]}/")
    t = threading.Thread(target=srv.serve_forever, daemon=True, name="replay")
    t.start()
    try:
        end = None if seconds is None else time.monotonic() + seconds
        while end is None or time.monotonic() < end:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
        srv.server_close()
    return 0
