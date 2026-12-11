"""Closed-loop regression tests for estimator headroom and estimator/policy coordination.

The real Daemon, Policy, Estimator, Locator and Verifier run against a small deterministic
link model (injected clock, dry-run shell, no sleeps). Only the link is simulated:
  - per direction: offered load, ISP capacity, shaped rate (read from the enforcer);
  - queue delay once the shaped rate exceeds 0.98 x the ISP capacity (a real link queues at about
    100 % of line): min(300, 5000 * (rate - 0.98 * cap) / rate) ms, else 1 ms (about 17 ms at 98.3 %); the probe RTT is 10 ms + the larger delay of the two directions;
  - achieved = min(offered, shaped rate, capacity).
EMULATED, SMOKE ONLY: this is a model, not a measurement of a real link.
"""
import os
import sys
import tempfile
import unittest

from laglens import daemon
from laglens.core.config import (Config, Device, EstimatorCfg, LocatorCfg, VerifyCfg, Wan)
from laglens.core.contracts import DeviceStats, Flow, Sample, WanStats
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lab"))
import stability  # noqa: E402

SETTLE_S = 5.0
QUEUE_KNEE = 0.98               # the model queues above this fraction of capacity
CAP90 = 90000                   # shape_frac x line for the 100 Mbit download
REGAIN_2_S = 405                # about 1.5 x the 269 s observed in scenario 2 (probe wait + climb)
REGAIN_3_S = 440                # about 1.5 x the 293 s observed in scenario 3
RUN_AFTER_BACK = 700            # steps simulated after capacity returns


class ClockLog(DecisionLog):
    """Decision log stamped with the simulated clock (the real log uses wall time)."""
    sim = None

    def write(self, type, **fields):
        fields.setdefault("ts", float(self.sim.t))
        return super().write(type, **fields)


class Sim:
    """Link model + collector. `script(sim, t)` changes capacity or load before sample t."""

    def __init__(self, tmp, wans=("wan1",), script=None, est=None, bloat=None):
        self.t = 0
        self.script = script
        self.bloat = bloat          # f(sim, wan, down_rate) -> extra down delay in ms
        self.wans = {}
        self.cap, self.offered = {}, {}
        ws = []
        for i, n in enumerate(wans, 1):
            ws.append(Wan(name=n, iface=f"r{i}", ifb=f"ifb-r{i}", down_kbit=100000, up_kbit=20000,
                          shape_frac=0.9, min_frac=0.1, probe_target=f"10.0.{i + 2}.2"))
            self.wans[n] = ws[-1]
            self.cap[(n, "down")], self.cap[(n, "up")] = 100000, 20000
            self.offered[(n, "down")] = self.offered[(n, "up")] = 0
        cfg = Config(
            lan_iface="r0", wans=ws, dry_run=True, level_override=2, interval_s=0.0,
            devices=[Device("call-laptop", "10.0.1.2")],
            estimator=est or EstimatorCfg(),
            locator=LocatorCfg(internet_excess_ms=20, home_excess_ms=15, util=0.8,
                               uploader_share=0.6),
            verify=VerifyCfg(after_s=10, improve_frac=0.2, ok_ms=10, bulk_guard_frac=0.5,
                             max_rollbacks_5min=3))
        self.cfg = cfg
        self.log = ClockLog(os.path.join(tmp, "d.jsonl"), memory=1_000_000)
        self.log.sim = self
        self.d = daemon.Daemon(cfg, self, Shell(dry_run=True), self.log)
        self.d.start()

    def rate(self, wan, d):
        w = self.wans[wan]
        line = w.down_kbit if d == "down" else w.up_kbit
        return self.d.enforcer.rates.get((wan, d), line * w.shape_frac)

    def _delay(self, wan, d):
        rate, cap = self.rate(wan, d), self.cap[(wan, d)]
        knee = QUEUE_KNEE * cap
        ms = min(300.0, 5000.0 * (rate - knee) / rate) if rate > knee else 1.0
        if d == "down" and self.bloat:
            ms += self.bloat(self, wan, rate)
        return ms

    def sample(self):
        if self.script:
            self.script(self, self.t)
        stats, dn, up = {}, 0.0, 0.0
        for n in self.wans:
            ach = {d: min(self.offered[(n, d)], self.rate(n, d), self.cap[(n, d)])
                   for d in ("down", "up")}
            rtt = 10.0 + max(self._delay(n, "down"), self._delay(n, "up"))
            stats[n] = WanStats(n, ach["down"] * 1000.0, ach["up"] * 1000.0, rtt)
            dn, up = dn + ach["down"], up + ach["up"]
        flows = [
            Flow("tcp|10.0.1.2|5000|1.1.1.1|443", "tcp", 4, "10.0.1.2", 5000, "1.1.1.1", 443,
                 kbps_up=up / 2, kbps_down=dn),
            Flow("tcp|10.0.1.3|5001|1.1.1.1|443", "tcp", 4, "10.0.1.3", 5001, "1.1.1.1", 443,
                 kbps_up=up / 2, kbps_down=0.0)]
        s = Sample(float(self.t), stats, {"call-laptop": DeviceStats("call-laptop", "10.0.1.2", 2.0)},
                   {}, {}, flows)
        self.t += 1
        return s

    def close(self):
        pass

    def run(self, steps):
        for _ in range(steps):
            self.d.step()
        return self.log.tail(10_000_000)


def rate_events(ev, d, wan="wan1", source=None):
    return [e for e in ev if e["type"] == "rate" and e["dir"] == d and e["wan"] == wan
            and (source is None or e["source"] == source)]


def decreases(ev, d, wan="wan1", after=0):
    return [e for e in rate_events(ev, d, wan) if e["new_kbit"] < e["old_kbit"] and e["ts"] >= after]


def rate_at(ev, d, ts, wan="wan1", default=CAP90):
    cur = default
    for e in rate_events(ev, d, wan):
        if e["ts"] <= ts:
            cur = e["new_kbit"]
    return cur


def double_cuts(ev, d, wan="wan1"):
    """Policy rate events with an estimator rate DECREASE on the same wan/dir in the 2 s before
    (the stability.py definition), computed from its own rate timeline."""
    tl = stability.effective_rates(ev, d)
    return sum(1 for p in tl if p[3] == "policy" and p[4] in (None, wan)
               and any(q[3] == "estimator" and q[2] < q[1] and q[4] in (None, wan)
                       and p[0] - 2.0 <= q[0] <= p[0] for q in tl))


def keeps_after_estimator_cut(ev):
    """verify `keep` events whose RATE_CUT action was created within SETTLE_S of an estimator cut."""
    acts = {e["id"]: e for e in ev if e["type"] == "action" and e["kind"] == "rate_cut"}
    bad = []
    for v in ev:
        a = acts.get(v["action_id"]) if v["type"] == "verify" and v["outcome"] == "keep" else None
        if a is None:
            continue
        p = a["params"]
        for e in decreases(ev, p["dir"], p["wan"]):
            if e["source"] == "estimator" and 0 <= a["ts"] - e["ts"] < SETTLE_S:
                bad.append(v)
    return bad


class HeadroomRegression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def sim(self, **kw):
        return Sim(self.tmp.name, **kw)

    # ---- helpers for the scenarios ------------------------------------
    def drop_and_restore(self, drop_t=100, back_t=400, low=20000, **kw):
        def script(s, t):
            s.offered[("wan1", "down")] = 95000
            if t == drop_t:
                s.cap[("wan1", "down")] = low
            if t == back_t:
                s.cap[("wan1", "down")] = 100000
        return self.sim(script=script, **kw)

    def check_no_double_cut(self, ev, wans=("wan1",)):
        for w in wans:
            for d in ("down", "up"):
                self.assertEqual(double_cuts(ev, d, w), 0, f"{w} {d}")
        self.assertEqual(keeps_after_estimator_cut(ev), [])

    # ---- 1 ------------------------------------------------------------
    def test_1_stable_full_capacity_stays_under_cap_without_sawtooth(self):
        def script(s, t):
            s.offered[("wan1", "down")] = 120000         # saturating: more than the line carries
        ev = self.sim(script=script).run(700)
        rates = [e["new_kbit"] for e in rate_events(ev, "down")]
        # the model queues above 0.98 x capacity, so a rate at the line would cut (sawtooth)
        self.assertEqual(len(decreases(ev, "down")), 0)
        self.assertLessEqual(max(rates + [CAP90]), CAP90)
        self.assertEqual(len(rate_events(ev, "down", source="policy")), 0)
        self.assertEqual([e for e in ev if e["type"] == "action" and e["kind"] == "rate_cut"], [])

    # ---- 2, 4, 10 -----------------------------------------------------
    def test_2_drop_then_restore_converges_and_regains_without_double_cut(self):
        sim = self.drop_and_restore()
        ev = sim.run(400 + RUN_AFTER_BACK)
        # converges to the 20 Mbit region within 20 steps of the drop and stays near it
        self.assertLessEqual(rate_at(ev, "down", 120), 20000 * 1.15)
        held = [rate_at(ev, "down", t) for t in range(120, 400)]
        self.assertLessEqual(max(held), 20000 * 1.25)            # probes are small and short
        self.assertGreaterEqual(min(held), 20000 * 0.5)
        self.check_no_double_cut(ev)
        # after restoration the rate regains 0.8 x cap within about 1.5 x the observed time
        regain = next((e["ts"] for e in rate_events(ev, "down")
                       if e["ts"] > 400 and e["new_kbit"] >= 0.8 * CAP90), None)
        self.assertIsNotNone(regain)
        self.assertLessEqual(regain - 400, REGAIN_2_S)
        self.assertLessEqual(max(e["new_kbit"] for e in rate_events(ev, "down")), CAP90)

    def test_4_idle_upload_is_not_reduced_during_a_download_fault(self):
        ev = self.drop_and_restore().run(200)
        self.assertGreater(len(decreases(ev, "down")), 0)
        self.assertEqual(rate_events(ev, "up"), [])

    def test_10_suppressed_events_record_the_overlapping_verdict(self):
        ev = self.drop_and_restore().run(200)
        sup = [e for e in ev if e["type"] == "suppressed"]
        self.assertGreater(len(sup), 0)
        for e in sup:
            self.assertEqual(e["reason"], "estimator_cut_within_settle")
            self.assertEqual((e["wan"], e["dir"], e["kind"]), ("wan1", "down", "LINE_DOWN"))
            self.assertLess(e["age_s"], SETTLE_S)
        # the first suppression is the same step as the first estimator cut
        first_cut = decreases(ev, "down")[0]["ts"]
        self.assertEqual(sup[0]["ts"], first_cut)
        self.assertEqual([e for e in ev if e["type"] == "action" and e["kind"] == "rate_cut"], [])

    # ---- 3, 8 ---------------------------------------------------------
    def persistent(self, **kw):
        """Capacity drops to 20 Mbit at t=100 and the ISP adds 22 ms of delay for 9 s that the
        rate does not fix (more than SETTLE_S). The estimator threshold of 25 ms tolerates it,
        the locator (20 ms) does not."""
        def bloat(s, wan, rate):
            return 22.0 if 100 <= s.t < 109 else 0.0
        return self.drop_and_restore(est=EstimatorCfg(delay_thr_ms=25), bloat=bloat, **kw)

    def test_8_persistent_congestion_after_settle_gets_a_policy_cut(self):
        ev = self.persistent().run(250)
        est = [e for e in decreases(ev, "down") if e["source"] == "estimator"]
        self.assertGreater(len(est), 0)
        cuts = [e for e in ev if e["type"] == "action" and e["kind"] == "rate_cut"]
        self.assertGreater(len(cuts), 0)
        self.assertGreaterEqual(cuts[0]["ts"] - est[0]["ts"], SETTLE_S)
        self.assertTrue(any(e["type"] == "suppressed" for e in ev))
        # the verify result is measured against the post-estimator delay, not the original spike
        keep = next(e for e in ev if e["type"] == "verify" and e["action_id"] == cuts[0]["id"])
        self.assertLess(keep["before_ms"], 40.0)
        self.assertEqual(keep["outcome"], "keep")
        self.check_no_double_cut(ev)

    def test_3_time_to_regain_from_the_decision_log(self):
        ev = self.persistent().run(400 + RUN_AFTER_BACK)
        rep = stability.stability(ev, 20000, "down", step_back_ts=400, back_isp_kbit=100000,
                                  cap_kbit=CAP90)
        self.assertTrue(rep["keep_found"])
        self.assertEqual(rep["regain_target_kbit"], round(0.8 * CAP90))
        self.assertIsNotNone(rep["time_to_regain_s"])
        self.assertLessEqual(rep["time_to_regain_s"], REGAIN_3_S)
        self.assertLessEqual(rep["max_rate_kbit_total"], CAP90)
        self.assertEqual(rep["policy_cuts_after_estimator_cut"], 0)
        self.assertEqual(rep["policy_cuts_after_estimator_cut_total"], 0)

    # ---- 11 -----------------------------------------------------------
    def test_11_default_config_persistent_congestion_keeps_policy_suppressed(self):
        """Shipped defaults (estimator delay_thr_ms 15 < locator 20 ms): 40 ms of ISP delay the
        rate cannot fix, from t=100 on. The estimator keeps cutting, so the policy stays
        suppressed; at the floor the policy has nothing left to cut."""
        self.assertEqual(EstimatorCfg().delay_thr_ms, 15)
        self.assertEqual(EstimatorCfg().policy_settle_s, SETTLE_S)

        def bloat(s, wan, rate):
            return 40.0 if s.t >= 100 else 0.0
        ev = self.drop_and_restore(back_t=10 ** 9, bloat=bloat).run(250)
        est = [e for e in decreases(ev, "down") if e["source"] == "estimator"]
        self.assertGreater(len(est), 1)
        self.assertGreater(len([e for e in ev if e["type"] == "suppressed"]), 0)
        cuts = [e for e in ev if e["type"] == "action" and e["kind"] == "rate_cut"]
        for c in cuts:
            self.assertFalse(any(0 <= c["ts"] - e["ts"] < SETTLE_S for e in est), c)
        rates = [e["new_kbit"] for e in rate_events(ev, "down")]
        self.assertEqual(rates, sorted(rates, reverse=True))            # monotonic down
        self.assertEqual(rates[-1], 10000)                              # min_frac x line
        self.assertEqual(rate_events(ev, "down", source="policy"), [])
        self.check_no_double_cut(ev)

    # ---- 5 ------------------------------------------------------------
    def test_5_loaded_upload_congestion_adapts_and_leaves_download_alone(self):
        def script(s, t):
            s.offered[("wan1", "up")] = 30000
            s.offered[("wan1", "down")] = 5000            # light: below attr_load, not blamed
            if t == 100:
                s.cap[("wan1", "up")] = 10000
        ev = self.sim(script=script).run(300)
        self.assertLessEqual(rate_at(ev, "up", 120, default=18000), 10000 * 1.15)
        self.assertGreater(len(decreases(ev, "up")), 0)
        self.assertEqual(rate_events(ev, "down"), [])
        self.assertTrue(all(e["dir"] == "up" for e in ev if e["type"] == "suppressed"))
        self.check_no_double_cut(ev)

    # ---- 6 ------------------------------------------------------------
    def test_6_simultaneous_upload_and_download_congestion(self):
        def script(s, t):
            s.offered[("wan1", "up")] = 30000
            s.offered[("wan1", "down")] = 95000
            if t == 100:
                s.cap[("wan1", "down")], s.cap[("wan1", "up")] = 20000, 10000
        ev = self.sim(script=script).run(400)
        self.assertLessEqual(rate_at(ev, "down", 140), 20000 * 1.15)
        self.assertLessEqual(rate_at(ev, "up", 140, default=18000), 10000 * 1.15)
        self.assertGreater(len(decreases(ev, "down")), 0)
        self.assertGreater(len(decreases(ev, "up")), 0)
        self.check_no_double_cut(ev)

    # ---- 7 ------------------------------------------------------------
    def test_7_wans_and_directions_are_independent(self):
        def script(s, t):
            for w in ("wan1", "wan2"):
                s.offered[(w, "down")] = 95000
            if t == 100:
                s.cap[("wan2", "down")] = 20000
        ev = self.sim(wans=("wan1", "wan2"), script=script).run(250)
        self.assertEqual([e for e in ev if e["type"] == "rate" and e["wan"] == "wan1"], [])
        self.assertGreater(len(decreases(ev, "down", "wan2")), 0)
        sup = [e for e in ev if e["type"] == "suppressed"]
        self.assertGreater(len(sup), 0)
        self.assertEqual({(e["wan"], e["dir"]) for e in sup}, {("wan2", "down")})
        self.assertEqual([e for e in ev if e["type"] == "action"
                          and e["params"].get("wan") == "wan1"], [])
        self.check_no_double_cut(ev, ("wan1", "wan2"))

    # ---- 9 ------------------------------------------------------------
    def test_9_stability_report_sees_no_double_cut(self):
        ev = self.persistent().run(300)
        for d in ("down", "up"):
            rep = stability.stability(ev, 20000, d)
            if rep["keep_found"]:
                self.assertEqual(rep["policy_cuts_after_estimator_cut"], 0)
                self.assertEqual(rep["policy_cuts_after_estimator_cut_total"], 0)
        self.assertTrue(stability.stability(ev, 20000, "down")["keep_found"])
        self.check_no_double_cut(ev)


if __name__ == "__main__":
    unittest.main()
