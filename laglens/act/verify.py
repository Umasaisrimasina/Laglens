"""VERIFY: keep or roll back each applied action (docs/02 section 5.12).

keep     if after <= before * (1 - improve_frac) or after <= ok_ms
rollback otherwise, or if bulk throughput fell below bulk_guard_frac of before
         (no starvation; skipped for user boosts), or if no samples arrive
         (the wait is extended once, then roll back).

Fail-open choice (review v1 #6): when the bulk guard cannot run (empty flow list at
action time, or no bulk samples in the window) the action is judged on latency alone
and the skip is reported through `drain_skipped()` so the daemon logs `guard_skipped`.
We do not roll back conservatively, because conntrack hiccups would then undo good cuts.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from laglens.core.contracts import Action, ActionKind, Sample, VerifyResult
from laglens.metrics.stats import pct

MetricFn = Callable[[Sample], Optional[float]]
BulkFn = Callable[[Sample], Optional[float]]


def bulk_kbps(sample: Sample) -> Optional[float]:
    """Default bulk throughput: total kbps of flows classed bulk (None if no flow list)."""
    if not sample.flows:
        return None
    return sum(f.kbps_up + f.kbps_down for f in sample.flows if f.cls == "bulk")


@dataclass
class _Pending:
    action: Action
    before_ms: float
    bulk_before: float
    deadline: float
    extended: bool = False
    metric: list = field(default_factory=list)
    bulk: list = field(default_factory=list)


class Verifier:
    def __init__(self, cfg):
        self.cfg = cfg.verify if hasattr(cfg, "verify") else cfg
        self._pending: dict[str, _Pending] = {}
        self._skipped: list[tuple[str, str]] = []

    def start(self, action: Action, before_ms: float, bulk_before: float = 0.0,
              now: Optional[float] = None) -> None:
        t0 = action.created_ts if now is None else now
        self._pending[action.id] = _Pending(action, before_ms, bulk_before,
                                            t0 + self.cfg.after_s)

    def pending(self, action_id: Optional[str] = None):
        if action_id is None:
            return list(self._pending)
        return action_id in self._pending

    def cancel(self, action_id: str) -> None:
        """Forget a pending action (it was expired or cancelled and already undone)."""
        self._pending.pop(action_id, None)

    def drain_skipped(self) -> list[tuple[str, str]]:
        out, self._skipped = self._skipped, []
        return out

    def tick(self, sample: Sample, metric_fn: MetricFn,
             bulk_fn: BulkFn = bulk_kbps) -> list[VerifyResult]:
        out: list[VerifyResult] = []
        for aid in list(self._pending):
            p = self._pending[aid]
            m = metric_fn(sample)
            if m is not None:
                p.metric.append(m)
            b = bulk_fn(sample)
            if b is not None:
                p.bulk.append(b)
            if sample.ts < p.deadline:
                continue
            if not p.metric and not p.extended:
                p.extended = True
                p.deadline += self.cfg.after_s
                continue
            out.append(self._decide(p))
            del self._pending[aid]
        return out

    def _decide(self, p: _Pending) -> VerifyResult:
        c = self.cfg
        if not p.metric:
            return VerifyResult(p.action.id, "rollback", p.before_ms, float("nan"),
                                guard="no samples after extended wait")
        after = pct(p.metric, 50)
        if p.action.kind != ActionKind.BOOST and p.bulk_before > 0 and not p.bulk:
            self._skipped.append((p.action.id, "bulk guard skipped: no bulk samples in the window"))
        if (p.action.kind != ActionKind.BOOST and p.bulk_before > 0 and p.bulk
                and pct(p.bulk, 50) < c.bulk_guard_frac * p.bulk_before):
            return VerifyResult(p.action.id, "rollback", p.before_ms, after,
                                guard=f"bulk throughput fell below {c.bulk_guard_frac * 100:.0f}%")
        if after <= p.before_ms * (1 - c.improve_frac) or after <= c.ok_ms:
            return VerifyResult(p.action.id, "keep", p.before_ms, after)
        return VerifyResult(p.action.id, "rollback", p.before_ms, after)
