"""LOCATE: rule-based fault location (docs/02 5.7)."""
from __future__ import annotations

from collections import deque
from typing import Optional

from laglens.core.contracts import Sample, Station, Verdict, VerdictKind

SLOW_MBPS = 24.0
RETRY_RATIO = 0.2
WINDOW_S = 300.0


class Baselines:
    """Minimum RTT over a rolling window, per key (a WAN or a device)."""

    def __init__(self, window_s: float = WINDOW_S):
        self.window_s = window_s
        self._data: dict[str, deque] = {}

    def update(self, key: str, ts: float, rtt: Optional[float]) -> None:
        if rtt is None:
            return
        q = self._data.setdefault(key, deque())
        q.append((ts, rtt))
        while q and q[0][0] < ts - self.window_s:
            q.popleft()

    def min(self, key: str) -> Optional[float]:
        q = self._data.get(key)
        return min(r for _, r in q) if q else None


class RuleLocator:
    def __init__(self, cfg):
        self.cfg = cfg
        self.loc = cfg.locator
        self.baselines = Baselines()
        self.last: Optional[Verdict] = None
        self._prev_dur: dict[str, int] = {}
        self._delta: dict[str, int] = {}

    # --- helpers -----------------------------------------------------------
    def _line_kbit(self, wan_name: str, direction: str, rates: dict) -> float:
        r = (rates or {}).get(wan_name, {}).get(direction)
        if r:
            return float(r)
        for w in self.cfg.wans:
            if w.name == wan_name:
                return float((w.down_kbit if direction == "down" else w.up_kbit) * w.shape_frac)
        return 0.0

    def _track_airtime(self, stations: dict[str, Station]) -> None:
        """Airtime used per station since the previous sample (0 on first sight)."""
        self._delta = {}
        for mac, st in stations.items():
            cur = st.tx_duration_us or 0
            self._delta[mac] = max(0, cur - self._prev_dur[mac]) if mac in self._prev_dur else 0
            self._prev_dur[mac] = cur

    def _culprit(self, stations: dict[str, Station]) -> str:
        """Station with the largest airtime share that is slow or retrying a lot."""
        delta = self._delta
        total = sum(delta.values()) or 1
        best, best_share = "", -1.0
        for mac, st in stations.items():
            slow = st.tx_bitrate_mbps is not None and st.tx_bitrate_mbps < SLOW_MBPS
            retry = st.tx_packets > 0 and st.tx_retries / st.tx_packets > RETRY_RATIO
            share = delta[mac] / total
            if (slow or retry) and share > best_share:
                best, best_share = mac, share
        return best

    @staticmethod
    def _conf(excess: float, thr: float) -> float:
        return round(min(1.0, excess / (2 * thr)), 3)

    # --- main API ----------------------------------------------------------
    def locate(self, sample: Sample, rates: dict | None = None) -> Verdict:
        L = self.loc
        for name, w in sample.wans.items():
            self.baselines.update("wan:" + name, sample.ts, w.rtt_ms)
        for name, d in sample.devices.items():
            self.baselines.update("dev:" + name, sample.ts, d.rtt_ms)

        self._track_airtime(sample.stations)
        missing = [f"wan:{n}" for n, w in sample.wans.items() if w.rtt_ms is None]
        if sample.wans and len(missing) == len(sample.wans) and not any(
                d.rtt_ms is not None for d in sample.devices.values()):
            return Verdict(VerdictKind.NONE, evidence={"missing": missing})

        # Rule 1: Wi-Fi (home leg slow)
        worst_dev, dev_excess = "", 0.0
        for name, d in sample.devices.items():
            base = self.baselines.min("dev:" + name)
            if d.rtt_ms is None or base is None:
                continue
            ex = d.rtt_ms - base
            if ex > dev_excess:
                worst_dev, dev_excess = name, ex
        if dev_excess > L.home_excess_ms:
            ev = {"device": worst_dev, "home_excess_ms": round(dev_excess, 1)}
            if sample.stations:
                mac = self._culprit(sample.stations)
                if mac:
                    return Verdict(VerdictKind.WIFI_STATION, target=mac,
                                   confidence=self._conf(dev_excess, L.home_excess_ms),
                                   metric_ms=dev_excess, evidence=ev)
            else:
                return Verdict(VerdictKind.WIFI_STATION, target="",
                               confidence=self._conf(dev_excess, L.home_excess_ms) * 0.5,
                               metric_ms=dev_excess, evidence=ev)

        # Rules 2-4: the WAN with the largest internet excess
        best_wan, best_ex = None, 0.0
        for name, w in sample.wans.items():
            base = self.baselines.min("wan:" + name)
            if w.rtt_ms is None or base is None:
                continue
            if w.rtt_ms - base > best_ex:
                best_wan, best_ex = name, w.rtt_ms - base
        if best_wan is not None and best_ex > L.internet_excess_ms:
            w = sample.wans[best_wan]
            down_k = self._line_kbit(best_wan, "down", rates)
            up_k = self._line_kbit(best_wan, "up", rates)
            down_util = (w.rx_bps or 0.0) / (down_k * 1000) if down_k else 0.0
            up_util = (w.tx_bps or 0.0) / (up_k * 1000) if up_k else 0.0
            ev = {"excess_ms": round(best_ex, 1), "down_util": round(down_util, 2),
                  "up_util": round(up_util, 2)}
            conf = self._conf(best_ex, L.internet_excess_ms)
            if down_util >= L.util:
                return Verdict(VerdictKind.LINE_DOWN, wan=best_wan, confidence=conf,
                               metric_ms=best_ex, evidence=ev)
            if up_util >= L.util:
                per_host: dict[str, float] = {}
                for f in sample.flows:
                    per_host[f.lan_ip] = per_host.get(f.lan_ip, 0.0) + f.kbps_up
                total = sum(per_host.values())
                if total > 0:
                    host, kb = max(per_host.items(), key=lambda kv: kv[1])
                    if kb / total >= L.uploader_share:
                        ev["share"] = round(kb / total, 2)
                        return Verdict(VerdictKind.HOME_UPLOADER, wan=best_wan, target=host,
                                       confidence=conf, metric_ms=best_ex, evidence=ev)
                return Verdict(VerdictKind.LINE_UP, wan=best_wan, confidence=conf,
                               metric_ms=best_ex, evidence=ev)
            return Verdict(VerdictKind.ISP_PATH, wan=best_wan, confidence=conf,
                           metric_ms=best_ex, evidence=ev)

        return Verdict(VerdictKind.NONE, evidence={"missing": missing} if missing else {})

    def update(self, sample: Sample, rates: dict | None = None) -> Optional[Verdict]:
        """Like locate(), but returns a verdict only when (kind, wan, target) changed."""
        v = self.locate(sample, rates)
        key = (v.kind, v.wan, v.target)
        if self.last is not None and key == (self.last.kind, self.last.wan, self.last.target):
            return None
        if self.last is None and v.kind == VerdictKind.NONE:
            self.last = v
            return None
        self.last = v
        return v
