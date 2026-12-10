"""EXPLAIN: one plain-English sentence per decision (docs/02 5.8). Templates only (D8)."""
from __future__ import annotations

import time
from typing import Optional

from laglens.core.contracts import Action, ActionKind, Verdict, VerdictKind, VerifyResult


def _who(ident: str, names: Optional[dict]) -> str:
    if not ident:
        return "a device"
    return (names or {}).get(ident, ident)


def _cause(v: Verdict, names: Optional[dict]) -> str:
    wan = (names or {}).get(v.wan, v.wan) or "the internet line"
    k = v.kind
    if k == VerdictKind.LINE_DOWN:
        return f"downloads filled the {wan} download line"
    if k == VerdictKind.LINE_UP:
        return f"uploads filled the {wan} upload line"
    if k == VerdictKind.HOME_UPLOADER:
        return f"{_who(v.target, names)}'s upload filled the {wan} upload line"
    if k == VerdictKind.WIFI_STATION:
        if v.target:
            return f"{_who(v.target, names)} is slowing the Wi-Fi for everyone"
        return "the Wi-Fi is congested (the slow device is not known)"
    if k == VerdictKind.ISP_PATH:
        return "the delay is outside your home, on your provider's network"
    return "no cause found"


def _action(a: Optional[Action], names: Optional[dict]) -> str:
    if a is None:
        return "none (nothing in your home to change)"
    p = a.params or {}
    if a.kind == ActionKind.RATE_CUT:
        rate = p.get("rate_kbit")
        tail = f" to {rate / 1000:.1f} Mbps" if isinstance(rate, (int, float)) else ""
        return f"the {p.get('direction', 'line')} shaping was lowered{tail}"
    if a.kind == ActionKind.HOST_BULK:
        return f"{_who(p.get('ip', ''), names)}'s traffic moved to the Bulk lane"
    if a.kind == ActionKind.AIRTIME:
        w = p.get("weight")
        tail = f" (weight {w})" if w is not None else ""
        return f"airtime for {_who(p.get('mac', ''), names)} reduced{tail}"
    if a.kind == ActionKind.PATH:
        return f"{_who(p.get('ip', ''), names)}'s new connections sent via the second line"
    if a.kind == ActionKind.BOOST:
        return f"{_who(p.get('ip', ''), names)}'s traffic moved to the Voice lane"
    return "call traffic marked for the Voice lane"


def _result(r: Optional[VerifyResult]) -> str:
    if r is None:
        return "not checked yet"
    after, before = f"{r.after_ms:+.0f} ms", f"{r.before_ms:+.0f} ms"
    if r.outcome == "keep":
        return f"{after} (was {before}), kept"
    if r.outcome == "rollback":
        why = f" ({r.guard})" if r.guard else ""
        return f"{after} (was {before}), rolled back{why}"
    return f"{after} (was {before}), expired"


def lag_report(verdict: Verdict, action: Optional[Action] = None,
               result: Optional[VerifyResult] = None, names: Optional[dict] = None,
               ts: Optional[float] = None) -> str:
    if ts is None:
        ts = action.created_ts if action and action.created_ts else time.time()
    hhmm = time.strftime("%H:%M", time.localtime(ts))
    if verdict.kind == VerdictKind.NONE:
        return f"{hhmm} \u00b7 No lag found ({verdict.metric_ms:+.0f} ms)."
    return (f"{hhmm} \u00b7 Your connection lagged ({verdict.metric_ms:+.0f} ms). "
            f"Cause: {_cause(verdict, names)}. "
            f"Action: {_action(action, names)}. "
            f"Result: {_result(result)}.")


def advice(verdict: Verdict, names: Optional[dict] = None) -> str:
    """Plain advice for cases where LagLens cannot change the Wi-Fi itself."""
    if verdict.kind == VerdictKind.WIFI_STATION:
        who = _who(verdict.target, names) if verdict.target else "the slowest device"
        return (f"Move {who} to 5 GHz or closer to the access point. "
                f"It adds {verdict.metric_ms:.0f} ms of delay for the others.")
    if verdict.kind == VerdictKind.ISP_PATH:
        return (f"The extra {verdict.metric_ms:.0f} ms is outside your home. "
                "Try again later or contact your provider.")
    return ""
