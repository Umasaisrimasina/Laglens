"""ESTIMATE: adaptive shaped rate for one WAN direction (docs/02 5.5). Pure, stdlib only."""
from __future__ import annotations

HOLD, DECREASE, INCREASE = "HOLD", "DECREASE", "INCREASE"
ATTR_HOLD = 10      # steps a direction stays 'loaded' after its load last reached attr_load
SETTLE = 5          # steps after a failed probe in which the queue drains (ceiling not lowered)


class Cusum:
    """One-sided CUSUM: S = max(0, S + x - k); a change is flagged when S > h."""

    def __init__(self, k: float, h: float):
        self.k = k
        self.h = h
        self.s = 0.0

    def update(self, x: float) -> bool:
        self.s = max(0.0, self.s + x - self.k)
        return self.s > self.h

    def reset(self) -> None:
        self.s = 0.0


class RateController:
    """Shaped-rate controller for one direction of one WAN.

    line_kbit is the nominal line rate. The rate starts at line * shape_frac and is
    always clamped to [min_frac, shape_frac] * line: it never grows past the static-CAKE
    rate, which keeps headroom below the ISP's own buffer and a fair comparison.
    """

    def __init__(self, line_kbit: float, shape_frac: float = 0.9, min_frac: float = 0.1,
                 delay_thr_ms: float = 15, load_thr: float = 0.75,
                 dec: float = 0.9, inc: float = 1.03, attr_load: float = 0.25,
                 inc_ticks: int = 3, probe_margin: float = 0.2, probe_confirm: int = 10,
                 probe_wait: int = 30, probe_wait_max: int = 600):
        self.line = float(line_kbit)
        self.base_rate = self.line * shape_frac
        self.min_rate = self.line * min_frac
        self.max_rate = self.base_rate          # cap: shape_frac x line (same as static CAKE)
        if self.min_rate > self.max_rate:
            raise ValueError(f"min_frac ({min_frac}) must not exceed shape_frac ({shape_frac})")
        self.delay_thr = delay_thr_ms
        self.load_thr = load_thr
        self.dec = dec
        self.inc = inc
        self.attr_load = attr_load      # min load for delay to be blamed on this direction
        self.inc_ticks = inc_ticks              # clean loaded steps before any increase
        self.probe_margin = probe_margin        # a probe may exceed the ceiling by this fraction
        self.probe_confirm = probe_confirm      # clean loaded steps above the ceiling to accept it
        self.probe_wait = probe_wait            # steps before the first probe after congestion
        self.probe_wait_max = probe_wait_max    # cap of the exponential back-off (steps)
        self.ceiling: float | None = None       # highest rate not yet seen to congest (None = unknown)
        self._wait = 0                          # steps during which probing above ceiling is barred
        self._level = 0                         # failed probes in a row (back-off exponent)
        self._settle = 0
        self._good = 0                          # consecutive clean loaded steps
        self._probe_ok = 0                      # clean loaded steps spent above the ceiling
        self.rate = self.base_rate
        self.state = HOLD
        self.baseline_rtt: float | None = None
        self.cusum = Cusum(k=delay_thr_ms / 2, h=4 * delay_thr_ms)
        self._lost_prev = False
        self._attr_ttl = 0

    def _clamp(self, rate: float) -> float:
        return max(self.min_rate, min(self.max_rate, rate))

    def clamp(self, rate: float) -> float:
        """Clamp a rate to [min_frac, shape_frac] x line."""
        return self._clamp(rate)

    def _loaded(self, achieved_kbit: float) -> bool:
        """True if this direction carries real demand (recently, so a line drop that cuts
        achieved/rate below attr_load is still attributed for ATTR_HOLD steps)."""
        if self.rate > 0 and achieved_kbit / self.rate >= self.attr_load:
            self._attr_ttl = ATTR_HOLD
        elif self._attr_ttl > 0:
            self._attr_ttl -= 1
        return self._attr_ttl > 0

    def _congested(self, new: float) -> float:
        """Learn from a congestion-driven decrease to `new`; return the rate to apply."""
        probing = self.ceiling is not None and self.rate > self.ceiling * 1.001
        self._good = self._probe_ok = 0
        if probing:
            # A probe above the ceiling failed: back to the last good rate, wait longer next time.
            self._level += 1
            self._wait = min(self.probe_wait * 2 ** (self._level - 1), self.probe_wait_max)
            self._settle = SETTLE
            return max(self.min_rate, min(new, self.ceiling))
        if self._settle == 0:
            # Capacity itself is lower than the ceiling believed: learn the new ceiling.
            self.ceiling = new if self.ceiling is None else min(self.ceiling, new)
            self._level = 0
            self._wait = self.probe_wait
        return new

    def notify_external(self, rate_kbit: float, congested: bool) -> None:
        """Another module (policy cut, rollback) set the rate. Adopt it without losing the
        learned ceiling; a congestion-driven cut that was kept also lowers the ceiling."""
        self.rate = self._clamp(float(rate_kbit))
        self._good = self._probe_ok = 0
        self.state = HOLD
        if congested:
            self.ceiling = self.rate if self.ceiling is None else min(self.ceiling, self.rate)
            self._wait = max(self._wait, self.probe_wait)

    def update(self, achieved_kbit: float, rtt_ms: float | None) -> int:
        """Feed one measurement; return the new shaped rate in kbit/s."""
        self._wait = max(0, self._wait - 1)
        self._settle = max(0, self._settle - 1)
        if rtt_ms is None:
            # Probe lost: treat as high delay for one step, then hold. An idle direction is
            # not blamed (the probe is shared by both directions of the WAN).
            if self._lost_prev or not self._loaded(achieved_kbit):
                self.state = HOLD
            else:
                self.rate = self._clamp(self._congested(self._clamp(self.rate * self.dec)))
                self.state = DECREASE
            self._lost_prev = True
            return int(self.rate)
        self._lost_prev = False

        b = self.baseline_rtt
        if b is None:
            b = self.baseline_rtt = rtt_ms
        elif rtt_ms < b:
            b = self.baseline_rtt = 0.5 * b + 0.5 * rtt_ms
        else:
            b = self.baseline_rtt = b + 0.002 * (rtt_ms - b)
        delta = rtt_ms - b
        load = achieved_kbit / self.rate if self.rate > 0 else 0.0

        if not self._loaded(achieved_kbit):
            # The RTT probe is shared by both directions. An idle direction cannot have
            # caused the delay, so it is never cut or snapped for it.
            self.cusum.reset()
            delta = min(delta, 0.0)
        elif self.cusum.update(delta):
            # Sustained jump: the line itself changed. Snap to what is actually achieved.
            self.cusum.reset()
            snap = max(self.min_rate, achieved_kbit * 0.9)
            if snap < self.rate:
                self.rate = self._clamp(self._congested(self._clamp(snap)))
                self.state = DECREASE
                return int(self.rate)

        if delta > self.delay_thr:
            self.rate = self._clamp(self._congested(self._clamp(self.rate * self.dec)))
            self.state = DECREASE
        elif load > self.load_thr:
            self._good += 1
            self.state = HOLD
            if self._good >= self.inc_ticks:
                if self.ceiling is None:
                    cap = self.max_rate
                elif self._wait > 0:
                    cap = self.ceiling
                else:
                    cap = self.ceiling * (1.0 + self.probe_margin)
                new = self._clamp(min(self.rate * self.inc, cap))
                if new > self.rate:
                    self.rate = new
                    self.state = INCREASE
            if self.ceiling is not None and self.rate > self.ceiling * 1.001:
                self._probe_ok += 1
                if self._probe_ok >= self.probe_confirm:    # probe held: accept the higher ceiling
                    self.ceiling = self.rate
                    self._level = self._probe_ok = 0
        else:
            # Little demand: no evidence about capacity either way, so hold. Pulling the rate
            # back toward the nominal base here would undo what congestion taught us.
            self._good = 0
            self.state = HOLD
        return int(self.rate)
