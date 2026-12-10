"""Pure metric functions (no I/O, no numpy). Definitions: docs/04 section 6."""
from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple


def pct(values: Sequence[float], p: float) -> float:
    """Percentile p (0..100) with linear interpolation between ranks."""
    if not values:
        raise ValueError("pct of empty sequence")
    if not 0 <= p <= 100:
        raise ValueError("p must be in 0..100")
    xs = sorted(values)
    k = (len(xs) - 1) * p / 100.0
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def added_latency(load: Sequence[float], idle: Sequence[float], p: float) -> float:
    """Percentile p of loaded RTTs minus the median idle RTT of the same run."""
    return pct(load, p) - pct(idle, 50)


def jitter(values: Sequence[float]) -> float:
    """Mean absolute difference of consecutive RTTs (0.0 for fewer than 2)."""
    if len(values) < 2:
        return 0.0
    diffs = [abs(b - a) for a, b in zip(values, values[1:])]
    return sum(diffs) / len(diffs)


def loss_pct(sent: int, received: int) -> float:
    """Lost probes / sent probes, in percent."""
    if sent <= 0:
        return 0.0
    return max(0.0, (sent - received) * 100.0 / sent)


def jain(xs: Sequence[float]) -> float:
    """Jain fairness index (sum x)^2 / (n * sum x^2). All-zero input counts as fair (1.0)."""
    if not xs:
        raise ValueError("jain of empty sequence")
    sq = sum(x * x for x in xs)
    if sq == 0:
        return 1.0
    return sum(xs) ** 2 / (len(xs) * sq)


def settle_time(series: Sequence[Tuple[float, float]], t_step: float,
                limit_ms: float, hold_s: float = 5.0) -> Optional[float]:
    """Seconds from t_step until the rolling-1 s p95 RTT is <= limit_ms and stays so for hold_s.

    series: (t_seconds, rtt_ms) samples sorted by time. limit_ms is absolute
    (caller passes idle median + 30). The rolling window at sample time t covers (t-1, t].
    Returns None if it never settles or the series ends before hold_s has elapsed.
    """
    pts = [(t, r) for t, r in series if t >= t_step]
    if not pts:
        return None
    start: Optional[float] = None
    for t, _ in pts:
        window = [r for tt, r in series if t - 1.0 < tt <= t]
        if pct(window, 95) <= limit_ms:
            if start is None:
                start = t
            if t - start >= hold_s:
                return start - t_step
        else:
            start = None
    # Never settled, or the series ended before hold_s elapsed.
    return None


def rpm(median_rtt_ms: float) -> float:
    """Simplified responsiveness: 60000 / median loaded RTT (ms)."""
    if median_rtt_ms <= 0:
        raise ValueError("median_rtt_ms must be > 0")
    return 60000.0 / median_rtt_ms


def mape(est: Sequence[float], truth: Sequence[float]) -> float:
    """Mean absolute percentage error of est against truth (truth must be non-zero)."""
    if not est or len(est) != len(truth):
        raise ValueError("est and truth must be non-empty and equal length")
    if any(t == 0 for t in truth):
        raise ValueError("truth contains zero")
    return sum(abs(e - t) / abs(t) for e, t in zip(est, truth)) * 100.0 / len(est)
