"""MONITOR: one Sample per interval from sysfs, ping, tc, iw and conntrack (docs/02 5.4).

All commands go through an injectable shell (`.read(argv) -> str`, '' on failure).
Reads run concurrently in a thread pool and are waited for at most one interval, so
one lost probe can't stall the loop. A failing source leaves its field None or empty
and logs at most one `error` event per source per minute.
"""
from __future__ import annotations

import logging
import os
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, wait
from typing import Callable, Optional

from laglens.core import validate
from laglens.core.contracts import DeviceStats, Flow, Sample, WanStats
from laglens.parsers.conntrack import lan_flows, parse_conntrack
from laglens.parsers.iw import parse_iw_station_dump
from laglens.parsers.ping import parse_ping
from laglens.parsers.tc import parse_cake_json

log = logging.getLogger("laglens.collector")

LOSS_WINDOW = 10
ERROR_EVERY_S = 60.0
BUSY_KBPS = 1000.0
MAX_WORKERS = 8


def _proc_ticks() -> Optional[float]:
    """utime + stime of this process in seconds, or None where /proc is absent."""
    try:
        with open("/proc/self/stat") as f:
            rest = f.read().rsplit(")", 1)[1].split()
        return (int(rest[11]) + int(rest[12])) / os.sysconf("SC_CLK_TCK")
    except (OSError, IndexError, ValueError, AttributeError):
        return None


class Collector:
    def __init__(self, cfg, shell, clock: Callable[[], float] = time.time,
                 decision_log=None, wifi_shell=None,
                 cpu_seconds: Callable[[], Optional[float]] = _proc_ticks):
        self.cfg = cfg
        self.shell = shell
        self.clock = clock
        self.dlog = decision_log
        self.cpu_seconds = cpu_seconds
        if wifi_shell is None and cfg.wifi.ssh:
            from laglens.core.shell import Shell
            wifi_shell = Shell(dry_run=False, ssh=cfg.wifi.ssh)
        self.wifi_shell = wifi_shell or shell
        # Room for two intervals of jobs, so one hung read can't starve the next sample.
        n_jobs = 4 * len(cfg.wans) + len(cfg.devices) + 2
        self._pool = ThreadPoolExecutor(max_workers=max(MAX_WORKERS, 2 * n_jobs))
        self._prev_ts: Optional[float] = None
        self._prev_if: dict[str, tuple[int, int]] = {}
        self._prev_flows: dict[str, tuple[int, int, int, int]] = {}
        self._seen: dict[str, list[float]] = {}      # key -> [seen_s, busy_s]
        self._loss: dict[str, deque] = {}
        self._last_err: dict[str, float] = {}
        self._prev_cpu: Optional[tuple[float, float]] = None

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)

    # --- error reporting ------------------------------------------------
    def _error(self, source: str, msg: str, now: float) -> None:
        last = self._last_err.get(source)
        if last is not None and now - last < ERROR_EVERY_S:
            return
        self._last_err[source] = now
        if self.dlog is not None:
            self.dlog.write("error", ts=now, source=source, msg=msg)
        else:
            log.warning("%s: %s", source, msg)

    # --- concurrent reads -----------------------------------------------
    def _run(self, jobs: dict[str, tuple]) -> dict[str, Optional[str]]:
        """jobs: name -> (shell, argv). Result text, or None on failure or timeout."""
        futs = {name: self._pool.submit(sh.read, argv) for name, (sh, argv) in jobs.items()}
        wait(list(futs.values()), timeout=max(self.cfg.interval_s, 0.05))
        out: dict[str, Optional[str]] = {}
        for name, f in futs.items():
            if not f.done():
                f.cancel()
                out[name] = None
                continue
            try:
                out[name] = f.result()
            except Exception:
                out[name] = None
        return out

    def _jobs(self) -> dict[str, tuple]:
        cfg, sh = self.cfg, self.shell
        jobs: dict[str, tuple] = {}
        for w in cfg.wans:
            i = validate.iface(w.iface)
            ifb = validate.iface(w.ifb or f"ifb-{w.iface}")
            base = f"/sys/class/net/{i}/statistics/"
            jobs[f"cnt:{w.name}"] = (sh, ["cat", base + "rx_bytes", base + "tx_bytes"])
            jobs[f"ping:{w.name}"] = (sh, ["ping", "-n", "-c", "1", "-W", "1", "-I", i,
                                           validate.ip(w.probe_target)])
            jobs[f"tc:{i}"] = (sh, ["tc", "-s", "-j", "qdisc", "show", "dev", i])
            jobs[f"tc:{ifb}"] = (sh, ["tc", "-s", "-j", "qdisc", "show", "dev", ifb])
        for d in cfg.devices:
            jobs[f"dev:{d.name}"] = (sh, ["ping", "-n", "-c", "1", "-W", "1",
                                          validate.ip(d.ip)])
        if cfg.wifi.iface:
            jobs["iw"] = (self.wifi_shell, ["iw", "dev", validate.iface(cfg.wifi.iface),
                                            "station", "dump"])
        jobs["conntrack"] = (sh, ["conntrack", "-L", "-o", "extended"])
        return jobs

    def _probe(self, key: str, rtt: Optional[float]) -> float:
        win = self._loss.setdefault(key, deque(maxlen=LOSS_WINDOW))
        win.append(rtt is None)
        return sum(win) / len(win)

    # --- main -------------------------------------------------------------
    def sample(self) -> Sample:
        now = self.clock()
        res = self._run(self._jobs())
        dt = (now - self._prev_ts) if self._prev_ts is not None else 0.0

        wans: dict[str, WanStats] = {}
        tins: dict[str, list] = {}
        for w in self.cfg.wans:
            rx = tx = None
            text = res.get(f"cnt:{w.name}")
            try:
                a, b = (int(x) for x in (text or "").split()[:2])
                if dt > 0 and w.iface in self._prev_if:
                    prx, ptx = self._prev_if[w.iface]
                    if a >= prx and b >= ptx:
                        rx, tx = (a - prx) * 8 / dt, (b - ptx) * 8 / dt
                else:
                    rx = tx = 0.0
                self._prev_if[w.iface] = (a, b)
            except ValueError:
                self._prev_if.pop(w.iface, None)
                self._error(f"counters:{w.iface}", "cannot read interface counters", now)
                rx = tx = None
            ptext = res.get(f"ping:{w.name}")
            rtt = parse_ping(ptext) if ptext else None
            if rtt is None and not ptext:
                self._error(f"ping:{w.name}", "no ping output", now)
            wans[w.name] = WanStats(w.name, rx, tx, rtt, self._probe("wan:" + w.name, rtt))
            for iface in (w.iface, w.ifb or f"ifb-{w.iface}"):
                t = res.get(f"tc:{iface}")
                try:
                    if not t:
                        raise ValueError("no output")
                    tins[iface] = parse_cake_json(t)
                except Exception:
                    self._error(f"tc:{iface}", "cannot read qdisc stats", now)

        devices: dict[str, DeviceStats] = {}
        for d in self.cfg.devices:
            ptext = res.get(f"dev:{d.name}")
            rtt = parse_ping(ptext) if ptext else None
            if rtt is None and not ptext:
                self._error(f"dev:{d.name}", "no ping output", now)
            devices[d.name] = DeviceStats(d.name, d.ip, rtt, self._probe("dev:" + d.name, rtt),
                                          d.mac)

        stations = {}
        if self.cfg.wifi.iface:
            try:
                t = res.get("iw")
                if not t:
                    raise ValueError("no output")
                stations = {s.mac: s for s in parse_iw_station_dump(t)}
            except Exception:
                self._error("iw", "cannot read station dump", now)

        flows = self._flows(res.get("conntrack"), dt, now)
        sample = Sample(ts=now, wans=wans, devices=devices, tins=tins, stations=stations,
                        flows=flows, cpu_percent=self._cpu(now))
        self._prev_ts = now
        return sample

    def _cpu(self, now: float) -> float:
        try:
            cpu = self.cpu_seconds()
        except Exception:
            cpu = None
        if cpu is None:
            return 0.0
        prev, self._prev_cpu = self._prev_cpu, (now, cpu)
        if prev is None or now <= prev[0]:
            return 0.0
        return max(0.0, 100.0 * (cpu - prev[1]) / (now - prev[0]))

    def _flows(self, text: Optional[str], dt: float, now: float) -> list[Flow]:
        if text is None:  # exception or timeout; '' is an empty table (Shell.read maps failure to '')
            self._error("conntrack", "cannot read conntrack table", now)
            return []  # keep _prev_flows so rates resume cleanly
        out: list[Flow] = []
        cur: dict[str, tuple[int, int, int, int]] = {}
        for e in parse_conntrack(text):
            fl = lan_flows([e], self.cfg.lan_cidr4, self.cfg.lan_cidr6)
            if not fl:
                continue
            f = fl[0]
            c = (e.orig_bytes, e.reply_bytes, e.orig_packets, e.reply_packets)
            cur[f.key] = c
            prev = self._prev_flows.get(f.key)
            seen = self._seen.setdefault(f.key, [0.0, 0.0])
            if prev is not None and dt > 0 and all(x >= y for x, y in zip(c, prev)):
                dub, ddb, dup, ddp = (x - y for x, y in zip(c, prev))
                f.kbps_up, f.kbps_down = dub * 8 / dt / 1000, ddb * 8 / dt / 1000
                f.pps_up, f.pps_down = dup / dt, ddp / dt
                f.size_up = dub / dup if dup else 0.0
                f.size_down = ddb / ddp if ddp else 0.0
                seen[0] += dt
                if f.kbps_up + f.kbps_down > BUSY_KBPS:
                    seen[1] += dt
            f.duration_s = seen[0]
            f.busy_frac = seen[1] / seen[0] if seen[0] > 0 else 0.0
            out.append(f)
        self._prev_flows = cur
        self._seen = {k: v for k, v in self._seen.items() if k in cur}
        return out
