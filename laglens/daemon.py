"""The loop: sense -> estimate -> classify -> locate -> decide -> enforce -> verify
(docs/02 section 5.13, docs/08 sections 2 and 4).

States: INIT -> PROBE -> SETUP -> RUN -> SAFE -> EXIT. Three loop exceptions in 30 s,
SIGINT or SIGTERM lead to safe mode (static CAKE, no marks). All kernel changes go
through the Enforcer. The collector and shell are injectable for tests.
"""
from __future__ import annotations

import dataclasses
import queue
import signal
import threading
import time
from collections import deque

from laglens.act.enforcer import Enforcer, EnforcerError
from laglens.act.policy import Policy, PolicyError
from laglens.act.probe import probe
from laglens.act.verify import Verifier, bulk_kbps
from laglens.brain.classifier import Classifier
from laglens.brain.estimator import RateController
from laglens.brain.locator import RuleLocator
from laglens.brain.report import advice, lag_report
from laglens.core.contracts import ActionKind, Level, VerdictKind
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell, ShellError

VERSION = "0.1"
ERR_LIMIT = 3
ERR_WINDOW_S = 30.0
RATE_CHANGE_FRAC = 0.02
TICK_EVERY = 10                # loops between `tick` events
STATES = ("INIT", "PROBE", "SETUP", "RUN", "SAFE", "EXIT")


class State:
    """Snapshot shared with the dashboard (read by another thread; replaced, not mutated)."""

    def __init__(self):
        self.phase = "INIT"
        self.level = ""
        self.verdict = None
        self.sample = None
        self.rates = {}
        self.actions = []
        self.pending = []               # action ids still being verified
        self.ts = 0.0


def _is_action_with_verify(a) -> bool:
    return a.kind not in (ActionKind.BOOST, ActionKind.MARK)


def _call(fn, *args):
    try:
        return fn(*args)
    except (EnforcerError, ShellError, ValueError) as e:
        return e


class Daemon:
    def __init__(self, cfg, collector, shell, log, intents=None, state=None):
        self.cfg = cfg
        self.collector = collector
        self.shell = shell
        self.log = log
        self.intents = intents if intents is not None else queue.Queue()
        self.state = state if state is not None else State()
        self.now = 0.0
        self.loops = 0
        self.stop_reason = ""
        self._errors = deque()
        self._last_verdict_key = None
        self.live = {}                       # action id -> Action (verifying or kept)
        self._est_cut = {}                   # (wan, dir) -> ts of the last estimator decrease
        self._est_in_window = {}             # RATE_CUT id -> estimator cuts on its WAN meanwhile
        self.reports = {}                    # action id -> Verdict
        self.names = {d.ip: d.name for d in cfg.devices}
        self.names.update({d.mac: d.name for d in cfg.devices if d.mac})

    # ---- states --------------------------------------------------------
    def _phase(self, name):
        self.state.phase = name

    def start(self):
        cfg = self.cfg
        self._phase("PROBE")
        self.caps = probe(cfg, self.shell)
        self.enforcer = Enforcer(cfg, self.shell, self.log, self.caps)
        self.policy = Policy(cfg, self.caps, clock=lambda: self.now)
        self.verifier = Verifier(cfg)
        self.classifier = Classifier(cfg)
        self.locator = RuleLocator(cfg)
        e = cfg.estimator
        self.ctrl = {}
        if e.enabled:
            for w in cfg.wans:
                for d, line in (("down", w.down_kbit), ("up", w.up_kbit)):
                    self.ctrl[(w.name, d)] = RateController(
                        line, w.shape_frac, w.min_frac, e.delay_thr_ms, e.load_thr, e.dec, e.inc,
                        e.attr_load, e.inc_ticks, e.probe_margin, e.probe_confirm, e.probe_wait,
                        e.probe_wait_max)
        self.state.level = self.caps.level.value
        self.log.write("start", version=VERSION, level=self.caps.level.value,
                       caps=dataclasses.asdict(self.caps) | {"level": self.caps.level.value},
                       config_name=f"{len(cfg.wans)} wan, lan {cfg.lan_iface}",
                       classifier=self.classifier.note, dry_run=bool(self.shell.dry_run))
        self._phase("SETUP")
        if self.caps.level != Level.DIAGNOSE:      # DIAGNOSE observes only
            self.enforcer.setup()
        self._phase("RUN")

    def safe_mode(self, reason):
        self._phase("SAFE")
        self.log.write("safe_mode", reason=reason)
        try:
            self.enforcer.safe_mode()
        except Exception as e:       # safe mode must never raise out of the daemon
            self.log.write("error", where="daemon.safe_mode", message=str(e))
        self.live.clear()
        self._est_in_window.clear()
        self.state.actions = []

    # ---- one iteration -------------------------------------------------
    def _rates_flat(self):
        return dict(self.enforcer.rates)

    def _rates_nested(self):
        out = {}
        for (wan, d), kbit in self.enforcer.rates.items():
            out.setdefault(wan, {})[d] = kbit
        return out

    def _cut_pending(self):
        """(wan, dir) pairs with a RATE_CUT still being verified."""
        out = set()
        for aid in self.verifier.pending():
            a = self.live.get(aid)
            if a is not None and a.kind == ActionKind.RATE_CUT:
                out.add((a.params["wan"], a.params["dir"]))
        return out

    def _estimate(self, sample):
        frozen = self._cut_pending()       # the estimator must not move a rate under verification
        for (wan, d), rc in self.ctrl.items():
            ws = sample.wans.get(wan)
            if ws is None or (wan, d) in frozen:
                continue
            cur = self.enforcer.rates.get((wan, d))
            if cur:
                if abs(cur - rc.rate) > RATE_CHANGE_FRAC * cur + 1:
                    # policy cut (kept) or rollback moved the rate: tell the controller so its
                    # ceiling and hold state stay coordinated instead of being overwritten
                    rc.notify_external(cur, congested=cur < rc.rate)
                rc.rate = rc.clamp(float(cur))   # an enforcer rate above the cap must not leak in
            achieved = ((ws.rx_bps if d == "down" else ws.tx_bps) or 0.0) / 1000.0
            new = rc.update(achieved, ws.rtt_ms)
            if cur and new != cur and (abs(new - cur) > RATE_CHANGE_FRAC * cur or cur > rc.max_rate):
                r = _call(self.enforcer.set_rate, wan, d, int(new))
                if isinstance(r, Exception):
                    self.log.write("error", where="daemon.estimate", message=str(r))
                elif new < cur:
                    self._note_est_cut(wan, d, sample.ts)

    def _note_est_cut(self, wan, d, ts):
        self._est_cut[(wan, d)] = ts
        for aid in self.verifier.pending():       # a pending cut on this WAN (other direction)
            a = self.live.get(aid)
            if a is not None and a.kind == ActionKind.RATE_CUT and a.params["wan"] == wan:
                self._est_in_window[aid] = self._est_in_window.get(aid, 0) + 1

    def _metric_fn(self):
        base = self.locator.baselines

        def metric(sample):
            worst = None
            for n, w in sample.wans.items():
                b = base.min("wan:" + n)
                if w.rtt_ms is not None and b is not None:
                    worst = max(worst if worst is not None else 0.0, w.rtt_ms - b)
            for n, d in sample.devices.items():
                b = base.min("dev:" + n)
                if d.rtt_ms is not None and b is not None:
                    worst = max(worst if worst is not None else 0.0, d.rtt_ms - b)
            return worst
        return metric

    def _apply(self, a, before_ms, sample, verify=True):
        r = _call(self.enforcer.apply, a)
        if isinstance(r, Exception):
            self.log.write("error", where="daemon.apply", message=f"{a.id} {a.kind.value}: {r}")
            self.policy.cancel(a.id)
            return False
        self.log.write("action", id=a.id, kind=a.kind.value, params=a.params,
                       ttl_s=a.ttl_s, reason=a.reason)
        self.live[a.id] = a
        if verify and _is_action_with_verify(a):
            bulk = bulk_kbps(sample)
            if bulk is None:               # no flow list: the starvation guard cannot run
                self.log.write("guard_skipped", action_id=a.id, kind=a.kind.value,
                               reason="no flow list (conntrack empty or failing) at action time")
            self.verifier.start(a, before_ms, bulk or 0.0, now=sample.ts)
        return True

    def _verdict(self, verdict, sample):
        key = (verdict.kind, verdict.wan, verdict.target)
        if key != self._last_verdict_key:
            first = self._last_verdict_key is None
            self._last_verdict_key = key
            if not (first and verdict.kind == VerdictKind.NONE):
                self.log.write("verdict", kind=verdict.kind.value, wan=verdict.wan,
                               target=verdict.target, confidence=verdict.confidence,
                               metric_ms=verdict.metric_ms, evidence=verdict.evidence)
                text = advice(verdict, self.names)
                if text:
                    self.log.write("advice", kind=verdict.kind.value, text=text)
        self.state.verdict = verdict
        actions = self.policy.intervene(verdict, sample, self._rates_flat(),
                                        est_cuts=self._est_cut,
                                        settle_s=self.cfg.estimator.policy_settle_s)
        for s in self.policy.drain_suppressed():
            self.log.write("suppressed", **s)
        for a in actions:
            if self._apply(a, verdict.metric_ms, sample):
                self.reports[a.id] = verdict

    def _verify(self, sample):
        results = self.verifier.tick(sample, self._metric_fn())
        for aid, why in self.verifier.drain_skipped():
            self.log.write("guard_skipped", action_id=aid, reason=why)
        for r in results:
            a = self.live.get(r.action_id)
            if r.outcome == "rollback" and a is not None:
                u = _call(self.enforcer.undo, a)
                if isinstance(u, Exception):
                    self.log.write("error", where="daemon.undo", message=f"{a.id}: {u}")
            self.policy.record_result(r, now=self.now)
            v = self.reports.get(r.action_id) or (a.verdict if a else None)
            text = lag_report(v, a, r, self.names, ts=sample.ts) if v is not None else ""
            extra = {}
            n_est = self._est_in_window.pop(r.action_id, 0)
            if n_est:
                extra["estimator_cuts_in_window"] = n_est
            self.log.write("verify", action_id=r.action_id, outcome=r.outcome,
                           before_ms=r.before_ms, after_ms=r.after_ms, guard=r.guard,
                           report=text, **extra)
            if r.outcome == "rollback" or (a is not None and a.ttl_s == 0):
                self.live.pop(r.action_id, None)

    def _expire(self):
        for a in self.policy.expire(self.now):
            u = _call(self.enforcer.undo, a)
            if isinstance(u, Exception):
                self.log.write("error", where="daemon.expire", message=f"{a.id}: {u}")
            self.live.pop(a.id, None)
            self._est_in_window.pop(a.id, None)
            self.verifier.cancel(a.id)     # no late verdict or back-off count for an undone action
            self.log.write("expire", id=a.id, kind=a.kind.value)

    def _intents(self, sample):
        while True:
            try:
                it = self.intents.get_nowait()
            except queue.Empty:
                return
            try:
                self._intent(it, sample)
            except (PolicyError, KeyError, ValueError, EnforcerError, ShellError) as e:
                self.log.write("error", where="daemon.intent", message=f"{it!r}: {e}")

    def _intent(self, it, sample):
        kind = it.get("kind")
        if kind == "boost":
            a = self.policy.boost(it["ip"], it["minutes"])
            self.log.write("intent", kind="boost", ip=it["ip"], minutes=it["minutes"])
            self._apply(a, 0.0, sample, verify=False)
        elif kind == "cancel":
            a = self.policy.cancel(it["id"])
            self.log.write("intent", kind="cancel", id=it["id"])
            if a is not None:
                self.enforcer.undo(a)
                self.live.pop(a.id, None)
                self._est_in_window.pop(a.id, None)
        elif kind == "correct":
            self.classifier.correct(it["flow"] if "flow" in it else it["ip"], it["cls"])
            self.log.write("intent", kind="correct", cls=it["cls"],
                           **({"flow": it["flow"]} if "flow" in it else {"ip": it["ip"]}))
        else:
            raise ValueError(f"unknown intent kind: {kind!r}")

    def step(self):
        sample = self.collector.sample()
        self.now = sample.ts
        self.classifier.classify(sample.flows)
        if self.caps.level != Level.DIAGNOSE:
            self.enforcer.mark_flows(sample.flows)
        if self.caps.level != Level.DIAGNOSE:
            self._estimate(sample)
        verdict = self.locator.locate(sample, self._rates_nested())
        self._intents(sample)
        self._verdict(verdict, sample)
        self._verify(sample)
        self._expire()
        st = self.state
        st.sample, st.ts = sample, sample.ts
        st.rates = self._rates_flat()
        st.actions = list(self.live.values())
        st.pending = list(self.verifier.pending())
        self.loops += 1
        if self.loops % TICK_EVERY == 0:
            self.log.write("tick", loops=self.loops, level=self.caps.level.value,
                           rates=self._rates_nested(), pending=self.verifier.pending(),
                           live=len(self.live), **_tick_sample(sample))

    def _error(self, where, exc):
        self.log.write("error", where=where, message=f"{type(exc).__name__}: {exc}")
        t = time.monotonic()
        self._errors.append(t)
        while self._errors and t - self._errors[0] > ERR_WINDOW_S:
            self._errors.popleft()
        return len(self._errors) >= ERR_LIMIT


def _tick_sample(sample):
    """Compact view of one sample for the `tick` event (read by replay and analysis)."""
    classes = {}
    for f in sample.flows:
        if f.cls:
            classes[f.cls] = classes.get(f.cls, 0) + 1
    return {
        "cpu": round(float(sample.cpu_percent or 0.0), 2),
        "wans": {n: {"rx_mbps": round(w.rx_bps / 1e6, 3), "tx_mbps": round(w.tx_bps / 1e6, 3),
                     "rtt_ms": w.rtt_ms, "loss": w.loss} for n, w in sample.wans.items()},
        "queues": {i: {t.name: round(t.avg_delay_us / 1000.0, 3) for t in tins}
                   for i, tins in sample.tins.items()},
        "classes": classes,
    }


def run(cfg, *, collector=None, shell=None, seconds=None, loops=None, log=None,
        intents=None, state=None, reset_on_exit=False, sleep=time.sleep) -> int:
    """Run the daemon. Returns the exit code (0 clean, 1 after a safe-mode fault)."""
    shell = shell or Shell(cfg.dry_run)
    log = log or DecisionLog(cfg.log_path)
    if collector is None:
        from laglens.sense.collector import Collector
        collector = Collector(cfg, shell, decision_log=log)
    d = Daemon(cfg, collector, shell, log, intents, state)

    got = {}

    def on_signal(signum, _frame):
        got["sig"] = signal.Signals(signum).name

    old = {}
    if threading.current_thread() is threading.main_thread():
        for s in (signal.SIGINT, signal.SIGTERM):
            old[s] = signal.signal(s, on_signal)
    code = 0
    reason = "exception"
    try:
        try:
            d.start()
        except Exception as e:
            log.write("error", where="daemon.start", message=f"{type(e).__name__}: {e}")
            d.enforcer.safe_mode() if hasattr(d, "enforcer") else None
            d._phase("EXIT")
            reason = "start failed"
            return 1
        deadline = None if seconds is None else time.monotonic() + seconds
        n = 0
        while True:
            if got:
                d.safe_mode(f"signal {got['sig']}")
                reason = f"signal {got['sig']}"
                break
            t0 = time.monotonic()
            try:
                d.step()
            except KeyboardInterrupt:
                got["sig"] = "SIGINT"
                continue
            except Exception as e:
                if d._error("daemon.loop", e):
                    d.safe_mode(f"{ERR_LIMIT} errors in {ERR_WINDOW_S:.0f} s")
                    code = 1
                    reason = "errors"
                    break
            n += 1
            if got:
                continue
            if loops is not None and n >= loops:
                reason = "loops"
                break
            if deadline is not None and time.monotonic() >= deadline:
                reason = "seconds"
                break
            sleep(max(0.0, cfg.interval_s - (time.monotonic() - t0)))
        if reset_on_exit:
            d.enforcer.reset()
            log.write("enforce", op="reset")
    finally:
        d._phase("EXIT")
        try:
            log.write("stop", reason=reason, loops=d.loops, code=code)
        except Exception:
            pass
        for s, h in old.items():
            signal.signal(s, h)
        close = getattr(collector, "close", None)
        if close:
            close()
    return code
