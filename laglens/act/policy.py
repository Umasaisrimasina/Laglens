"""DECIDE: verdict x level -> actions (docs/02 section 5.11, spec 04 req 4 and 5).

Mapping (only when the capability level allows it):
  LINE_DOWN / LINE_UP  RATE_CUT rate x 0.85 on that direction  (all levels but DIAGNOSE)
  HOME_UPLOADER        HOST_BULK(ip), ttl safety.action_ttl_s   (all levels but DIAGNOSE)
  WIFI_STATION         AIRTIME(mac, hog_weight), same ttl       (FULL only)
  ISP_PATH             PATH(top bulk host), ttl 300             (FULL only, 2 WANs)
DIAGNOSE yields no actions. Guardrails: one live intervention per WAN, back-off
after max_rollbacks_5min rollbacks, user boosts limited in number and duration.
The clock is injectable; Action.undo is left empty (the enforcer fills it).
"""
from __future__ import annotations

import time

from laglens.core.contracts import Action, ActionKind, Level, VerdictKind

CUT_FACTOR = 0.85
PATH_TTL_S = 300
BACKOFF_S = 60
ROLLBACK_WINDOW_S = 300
MARK_CLASSES = ("voice", "game", "video", "bulk")


class PolicyError(Exception):
    """A user intent was refused (limits, level, bad arguments)."""


class Policy:
    def __init__(self, cfg, caps, clock=time.monotonic):
        self.cfg = cfg
        self.caps = caps
        self.clock = clock
        self._n = 0
        self.active: dict[str, Action] = {}    # id -> action (interventions and boosts)
        self._wan_of: dict[str, str] = {}      # intervention id -> wan holding the slot
        self._rollbacks: list[float] = []
        self.backoff_until = 0.0
        self._suppressed: list[dict] = []

    # ---- helpers -------------------------------------------------------
    @property
    def level(self) -> Level:
        return self.caps.level

    def _new(self, kind, params, ttl_s, reason, verdict, now) -> Action:
        self._n += 1
        return Action(f"a{self._n}", kind, params, {}, ttl_s=ttl_s, reason=reason,
                      verdict=verdict, created_ts=now)

    def _wan(self, name):
        for w in self.cfg.wans:
            if w.name == (name or self.cfg.wans[0].name):
                return w
        return None

    def busy(self, wan: str) -> bool:
        return wan in self._wan_of.values()

    def in_backoff(self, now=None) -> bool:
        return (self.clock() if now is None else now) < self.backoff_until

    # ---- verdict -> actions -------------------------------------------
    def drain_suppressed(self) -> list[dict]:
        out, self._suppressed = self._suppressed, []
        return out

    def intervene(self, verdict, sample=None, rates=None, est_cuts=None,
                  settle_s=0.0) -> list[Action]:
        """rates: {(wan, "up"|"down"): applied kbit}; missing = static shaped rate.
        est_cuts: {(wan, dir): ts of the last estimator decrease}. A line verdict on the same
        (wan, dir) within settle_s of such a cut is suppressed (no action, no slot, no
        back-off) and recorded for drain_suppressed()."""
        now = self.clock()
        if self.level == Level.DIAGNOSE or verdict.kind == VerdictKind.NONE:
            return []
        if self.in_backoff(now):
            return []
        wan = self._wan(verdict.wan)
        if wan is None or self.busy(wan.name):
            return []
        if self._settling(verdict, wan, rates or {}, est_cuts, settle_s, now):
            return []
        action = self._map(verdict, wan, sample, rates or {}, now)
        if action is None:
            return []
        self.active[action.id] = action
        self._wan_of[action.id] = wan.name
        return [action]

    def _settling(self, v, wan, rates, est_cuts, settle_s, now) -> bool:
        if not est_cuts or settle_s <= 0 or v.kind not in (VerdictKind.LINE_DOWN,
                                                          VerdictKind.LINE_UP):
            return False
        d = "down" if v.kind == VerdictKind.LINE_DOWN else "up"
        ts = est_cuts.get((wan.name, d))
        if ts is None or now - ts >= settle_s:
            return False
        line = wan.down_kbit if d == "down" else wan.up_kbit
        cur = rates.get((wan.name, d), int(line * wan.shape_frac))
        if max(int(cur * CUT_FACTOR), max(int(line * wan.min_frac), 1)) >= cur:
            return False                       # at the floor: _map makes no cut, nothing skipped
        self._suppressed.append({"kind": v.kind.value, "wan": wan.name, "dir": d,
                                 "reason": "estimator_cut_within_settle",
                                 "age_s": round(now - ts, 3), "settle_s": settle_s,
                                 "estimator_cut_ts": ts, "metric_ms": v.metric_ms})
        return True

    def _map(self, v, wan, sample, rates, now):
        k = v.kind
        ttl = float(self.cfg.safety.action_ttl_s)
        if k in (VerdictKind.LINE_DOWN, VerdictKind.LINE_UP):
            d = "down" if k == VerdictKind.LINE_DOWN else "up"
            line = wan.down_kbit if d == "down" else wan.up_kbit
            cur = rates.get((wan.name, d), int(line * wan.shape_frac))
            floor = max(int(line * wan.min_frac), 1)
            new = max(int(cur * CUT_FACTOR), floor)
            if new >= cur:
                return None                    # already at the floor
            return self._new(ActionKind.RATE_CUT, {"wan": wan.name, "dir": d, "kbit": new},
                             0.0, f"{k.value}: {d} {cur} -> {new} kbit", v, now)
        if k == VerdictKind.HOME_UPLOADER:
            if not v.target:
                return None
            return self._new(ActionKind.HOST_BULK, {"ip": v.target}, ttl,
                             f"home uploader {v.target}", v, now)
        if k == VerdictKind.WIFI_STATION:
            if self.level != Level.FULL or not v.target:
                return None                    # PARTIAL/ADDON: advice only
            return self._new(ActionKind.AIRTIME,
                             {"mac": v.target, "weight": self.cfg.wifi.hog_weight}, ttl,
                             f"wifi hog {v.target}", v, now)
        if k == VerdictKind.ISP_PATH:
            if self.level != Level.FULL or len(self.cfg.wans) < 2 or sample is None:
                return None
            ip = self._top_bulk_host(sample)
            if ip is None:
                return None
            return self._new(ActionKind.PATH, {"ip": ip}, float(PATH_TTL_S),
                             f"ISP path: bulk host {ip} to the other WAN", v, now)
        return None

    @staticmethod
    def _top_bulk_host(sample):
        tot: dict[str, float] = {}
        for f in sample.flows:
            if f.cls == "bulk":
                tot[f.lan_ip] = tot.get(f.lan_ip, 0.0) + f.kbps_up + f.kbps_down
        return max(tot, key=tot.get) if tot else None

    # ---- marks ---------------------------------------------------------
    def marks(self, sample) -> list[Action]:
        """MARK per classified flow, refreshed each loop (not tracked or verified)."""
        if self.level == Level.DIAGNOSE:
            return []
        now = self.clock()
        out = []
        for f in sample.flows:
            if f.cls in MARK_CLASSES and not f.abstained:
                out.append(self._new(ActionKind.MARK,
                                     {"cls": f.cls, "ip": f.lan_ip, "proto": f.proto,
                                      "port": f.lan_port, "family": f.family},
                                     0.0, "classifier mark", None, now))
        return out

    # ---- intents -------------------------------------------------------
    def boost(self, ip, minutes) -> Action:
        now = self.clock()
        if self.level == Level.DIAGNOSE:
            raise PolicyError("boost not available at DIAGNOSE level")
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 1:
            raise PolicyError(f"invalid boost minutes: {minutes!r}")
        if minutes > self.cfg.safety.boost_max_min:
            raise PolicyError(f"boost longer than {self.cfg.safety.boost_max_min} min")
        live = [a for a in self.active.values() if a.kind == ActionKind.BOOST]
        if len(live) >= self.cfg.safety.max_boosts:
            raise PolicyError(f"at most {self.cfg.safety.max_boosts} active boosts")
        if any(a.params["ip"] == ip for a in live):
            raise PolicyError(f"{ip} already boosted")
        a = self._new(ActionKind.BOOST, {"ip": ip, "minutes": minutes}, minutes * 60.0,
                      f"user boost {ip} for {minutes} min", None, now)
        self.active[a.id] = a
        return a

    def cancel(self, action_id):
        """Forget an active action; the caller undoes it. Returns it or None."""
        a = self.active.pop(action_id, None)
        self._wan_of.pop(action_id, None)
        return a

    # ---- time and results ---------------------------------------------
    def expire(self, now=None) -> list[Action]:
        """Drop actions whose ttl ran out; the caller undoes the returned list."""
        now = self.clock() if now is None else now
        gone = [a for a in self.active.values()
                if a.ttl_s > 0 and now >= a.created_ts + a.ttl_s]
        for a in gone:
            self.cancel(a.id)
        return gone

    def record_result(self, result, now=None) -> None:
        """Feed a VerifyResult: frees the WAN on rollback or a kept untimed action,
        and starts the back-off after max_rollbacks_5min rollbacks in 5 min."""
        now = self.clock() if now is None else now
        a = self.active.get(result.action_id)
        if result.outcome == "rollback":
            self.cancel(result.action_id)
            self._rollbacks = [t for t in self._rollbacks if now - t < ROLLBACK_WINDOW_S]
            self._rollbacks.append(now)
            if len(self._rollbacks) >= self.cfg.verify.max_rollbacks_5min:
                self.backoff_until = now + BACKOFF_S
                self._rollbacks = []
        elif result.outcome == "expired":
            self.cancel(result.action_id)
        elif result.outcome == "keep" and a is not None and a.ttl_s == 0:
            self.cancel(result.action_id)      # permanent change (rate cut): slot free
