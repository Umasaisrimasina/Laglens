"""Policy tests: verdict x level table, one per WAN, back-off, boosts (docs/02 5.11)."""
import unittest

from laglens.act.policy import Policy, PolicyError
from laglens.core.config import Config, Wan, Wifi
from laglens.core.contracts import (ActionKind, Capabilities, Flow, Level, Sample,
                                    Verdict, VerdictKind, VerifyResult)

K = ActionKind
V = VerdictKind
LEVELS = [Level.FULL, Level.PARTIAL, Level.ADDON, Level.DIAGNOSE]


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def wan(name="wan1", iface="r1"):
    return Wan(name=name, iface=iface, ifb=f"ifb-{iface}", down_kbit=100000, up_kbit=20000,
               probe_target="10.0.3.2", shape_frac=0.9, min_frac=0.1)


def cfg(two=False):
    return Config(lan_iface="r0", wans=[wan()] + ([wan("wan2", "r2")] if two else []),
                  wifi=Wifi(iface="wlan0"))


def caps(level):
    return Capabilities(level, True, True, True, True, True, True, True, "wlan0")


def flow(ip, cls, kbps, port=1000):
    return Flow(f"tcp|{ip}|{port}|1.1.1.1|443", "tcp", 4, ip, port, "1.1.1.1", 443,
                kbps_up=kbps, cls=cls)


def sample(flows=()):
    return Sample(0.0, {}, {}, {}, {}, list(flows))


def verdict(kind, target="", wan="wan1"):
    return Verdict(kind, wan=wan, target=target, confidence=0.9, metric_ms=40)


def make(level, two=False):
    clk = Clock()
    return Policy(cfg(two), caps(level), clock=clk), clk


BULK = sample([flow("10.0.1.9", "bulk", 5000), flow("10.0.1.3", "bulk", 100)])

# (verdict kind, target, expected kind per level FULL, PARTIAL, ADDON, DIAGNOSE)
TABLE = [
    (V.NONE, "", [None, None, None, None]),
    (V.LINE_DOWN, "", [K.RATE_CUT, K.RATE_CUT, K.RATE_CUT, None]),
    (V.LINE_UP, "", [K.RATE_CUT, K.RATE_CUT, K.RATE_CUT, None]),
    (V.HOME_UPLOADER, "10.0.1.2", [K.HOST_BULK, K.HOST_BULK, K.HOST_BULK, None]),
    (V.WIFI_STATION, "aa:bb:cc:dd:ee:01", [K.AIRTIME, None, None, None]),
    (V.ISP_PATH, "", [K.PATH, None, None, None]),
]


class TableTest(unittest.TestCase):
    def test_verdict_by_level(self):
        for kind, target, expected in TABLE:
            for level, want in zip(LEVELS, expected):
                with self.subTest(verdict=kind.value, level=level.value):
                    p, _ = make(level, two=True)
                    acts = p.intervene(verdict(kind, target), BULK, {})
                    self.assertEqual([a.kind for a in acts], [want] if want else [])

    def test_isp_path_single_wan_reports_only(self):
        p, _ = make(Level.FULL, two=False)
        self.assertEqual(p.intervene(verdict(V.ISP_PATH), BULK, {}), [])

    def test_params_and_ttl(self):
        p, _ = make(Level.FULL, two=True)
        a = p.intervene(verdict(V.HOME_UPLOADER, "10.0.1.2"), BULK, {})[0]
        self.assertEqual((a.params, a.ttl_s, a.id), ({"ip": "10.0.1.2"}, 120, "a1"))
        a = p.intervene(verdict(V.WIFI_STATION, "aa:bb:cc:dd:ee:01", wan="wan2"), BULK, {})[0]
        self.assertEqual(a.params, {"mac": "aa:bb:cc:dd:ee:01", "weight": 64})
        self.assertEqual(a.ttl_s, 120)

    def test_path_picks_top_bulk_host(self):
        p, _ = make(Level.FULL, two=True)
        a = p.intervene(verdict(V.ISP_PATH), BULK, {})[0]
        self.assertEqual((a.params, a.ttl_s), ({"ip": "10.0.1.9"}, 300))
        p, _ = make(Level.FULL, two=True)
        self.assertEqual(p.intervene(verdict(V.ISP_PATH), sample(), {}), [])

    def test_rate_cut_values(self):
        p, _ = make(Level.FULL)
        a = p.intervene(verdict(V.LINE_DOWN), None, {})[0]
        self.assertEqual(a.params, {"wan": "wan1", "dir": "down", "kbit": 76500})  # 90000*0.85
        p, _ = make(Level.FULL)
        a = p.intervene(verdict(V.LINE_UP), None, {("wan1", "up"): 10000})[0]
        self.assertEqual(a.params, {"wan": "wan1", "dir": "up", "kbit": 8500})
        self.assertEqual(a.ttl_s, 0)

    def test_rate_cut_stops_at_floor(self):
        p, _ = make(Level.FULL)
        self.assertEqual(p.intervene(verdict(V.LINE_UP), None, {("wan1", "up"): 2000}), [])
        a = p.intervene(verdict(V.LINE_UP), None, {("wan1", "up"): 2100})[0]
        self.assertEqual(a.params["kbit"], 2000)

    def test_unknown_wan(self):
        p, _ = make(Level.FULL)
        self.assertEqual(p.intervene(verdict(V.LINE_UP, wan="nope"), None, {}), [])


class GuardrailTest(unittest.TestCase):
    def test_one_per_wan(self):
        p, _ = make(Level.FULL, two=True)
        a = p.intervene(verdict(V.LINE_DOWN), None, {})[0]
        self.assertEqual(p.intervene(verdict(V.HOME_UPLOADER, "10.0.1.2"), None, {}), [])
        other = p.intervene(verdict(V.LINE_DOWN, wan="wan2"), None, {})
        self.assertEqual(len(other), 1)
        p.record_result(VerifyResult(a.id, "rollback", 40, 40), now=1001)
        self.assertEqual(len(p.intervene(verdict(V.HOME_UPLOADER, "10.0.1.2"), None, {})), 1)

    def test_keep_frees_untimed_only(self):
        p, _ = make(Level.FULL)
        a = p.intervene(verdict(V.LINE_DOWN), None, {})[0]
        p.record_result(VerifyResult(a.id, "keep", 40, 10))
        b = p.intervene(verdict(V.HOME_UPLOADER, "10.0.1.2"), None, {})[0]
        p.record_result(VerifyResult(b.id, "keep", 40, 10))
        self.assertEqual(p.intervene(verdict(V.LINE_UP), None, {}), [])  # b holds the slot
        self.assertIn(b.id, p.active)

    def test_ttl_expiry_frees_wan(self):
        p, clk = make(Level.FULL)
        b = p.intervene(verdict(V.HOME_UPLOADER, "10.0.1.2"), None, {})[0]
        clk.t += 119
        self.assertEqual(p.expire(), [])
        clk.t += 2
        self.assertEqual([a.id for a in p.expire()], [b.id])
        self.assertEqual(len(p.intervene(verdict(V.LINE_UP), None, {})), 1)

    def _rollback(self, p, kind=V.LINE_UP, t=None):
        a = p.intervene(verdict(kind), None, {})[0]
        p.record_result(VerifyResult(a.id, "rollback", 40, 40), now=t)

    def test_backoff_after_three_rollbacks(self):
        p, clk = make(Level.FULL)
        for _ in range(3):
            self._rollback(p)
            clk.t += 10
        self.assertTrue(p.in_backoff())
        self.assertEqual(p.intervene(verdict(V.LINE_UP), None, {}), [])
        clk.t += 61
        self.assertFalse(p.in_backoff())
        self.assertEqual(len(p.intervene(verdict(V.LINE_UP), None, {})), 1)

    def test_no_backoff_when_rollbacks_spread_out(self):
        p, clk = make(Level.FULL)
        for _ in range(3):
            self._rollback(p)
            clk.t += 200
        self.assertFalse(p.in_backoff())

    def test_two_rollbacks_no_backoff(self):
        p, clk = make(Level.FULL)
        for _ in range(2):
            self._rollback(p)
        self.assertFalse(p.in_backoff())


class BoostTest(unittest.TestCase):
    def test_boost_action(self):
        p, clk = make(Level.PARTIAL)
        a = p.boost("10.0.1.2", 30)
        self.assertEqual((a.kind, a.params, a.ttl_s), (K.BOOST, {"ip": "10.0.1.2", "minutes": 30}, 1800))
        self.assertEqual(a.created_ts, clk.t)

    def test_limits(self):
        p, _ = make(Level.FULL)
        p.boost("10.0.1.2", 60)
        p.boost("10.0.1.3", 5)
        with self.assertRaises(PolicyError):
            p.boost("10.0.1.4", 5)
        p2, _ = make(Level.FULL)
        for bad in (0, -1, 61, True, "5", 1.5):
            with self.assertRaises(PolicyError):
                p2.boost("10.0.1.2", bad)

    def test_duplicate_and_diagnose(self):
        p, _ = make(Level.FULL)
        p.boost("10.0.1.2", 5)
        with self.assertRaises(PolicyError):
            p.boost("10.0.1.2", 5)
        d, _ = make(Level.DIAGNOSE)
        with self.assertRaises(PolicyError):
            d.boost("10.0.1.2", 5)

    def test_expiry_and_cancel_free_slots(self):
        p, clk = make(Level.FULL)
        a = p.boost("10.0.1.2", 1)
        b = p.boost("10.0.1.3", 10)
        clk.t += 61
        self.assertEqual([x.id for x in p.expire()], [a.id])
        p.boost("10.0.1.4", 1)
        with self.assertRaises(PolicyError):
            p.boost("10.0.1.5", 1)
        self.assertEqual(p.cancel(b.id).id, b.id)
        self.assertIsNone(p.cancel(b.id))
        p.boost("10.0.1.5", 1)

    def test_boost_does_not_hold_wan(self):
        p, _ = make(Level.FULL)
        p.boost("10.0.1.2", 5)
        self.assertEqual(len(p.intervene(verdict(V.LINE_UP), None, {})), 1)

    def test_boost_during_backoff_allowed(self):
        p, clk = make(Level.FULL)
        p.backoff_until = clk.t + 60
        p.boost("10.0.1.2", 5)


class MarksTest(unittest.TestCase):
    def test_marks(self):
        s = sample([flow("10.0.1.2", "voice", 50, 1), flow("10.0.1.2", "best_effort", 5, 2),
                    flow("10.0.1.3", "game", 20, 3)])
        p, _ = make(Level.ADDON)
        m = p.marks(s)
        self.assertEqual([(a.kind, a.params["cls"], a.params["port"]) for a in m],
                         [(K.MARK, "voice", 1), (K.MARK, "game", 3)])
        self.assertEqual(len({a.id for a in m}), 2)
        d, _ = make(Level.DIAGNOSE)
        self.assertEqual(d.marks(s), [])


class SettleTest(unittest.TestCase):
    """Estimator-policy coordination: no line cut right after an estimator cut (5.11)."""

    def go(self, kind=V.LINE_DOWN, cuts=None, settle=5.0, wan_name="wan1", two=False, target=""):
        p, clk = make(Level.FULL, two)
        out = p.intervene(verdict(kind, target, wan_name), None, {}, est_cuts=cuts, settle_s=settle)
        return p, clk, out

    def test_same_dir_within_settle_suppressed(self):
        cut = {("wan1", "down"): 998.0}
        p, clk, out = self.go(cuts=cut)
        self.assertEqual(out, [])
        (s,) = p.drain_suppressed()
        self.assertEqual((s["kind"], s["wan"], s["dir"], s["reason"]),
                         ("LINE_DOWN", "wan1", "down", "estimator_cut_within_settle"))
        self.assertEqual((s["age_s"], s["settle_s"], s["estimator_cut_ts"], s["metric_ms"]),
                         (2.0, 5.0, 998.0, 40))
        self.assertEqual(p.drain_suppressed(), [])

    def test_line_up_while_only_down_cut_not_suppressed(self):
        p, clk, out = self.go(V.LINE_UP, {("wan1", "down"): 999.0})
        self.assertEqual([a.kind for a in out], [K.RATE_CUT])
        self.assertEqual(p.drain_suppressed(), [])

    def test_line_up_same_dir_suppressed(self):
        p, clk, out = self.go(V.LINE_UP, {("wan1", "up"): 999.0})
        self.assertEqual(out, [])
        (s,) = p.drain_suppressed()
        self.assertEqual((s["kind"], s["dir"]), ("LINE_UP", "up"))
        p, clk, out = self.go(V.LINE_DOWN, {("wan1", "up"): 999.0})    # other direction
        self.assertEqual([a.kind for a in out], [K.RATE_CUT])

    def test_at_floor_not_logged_as_suppressed(self):
        p, clk = make(Level.FULL)
        out = p.intervene(verdict(V.LINE_DOWN), None, {("wan1", "down"): 10000},
                          est_cuts={("wan1", "down"): 1000.0}, settle_s=5.0)
        self.assertEqual((out, p.drain_suppressed()), ([], []))

    def test_busy_and_backoff_guards_run_before_suppression(self):
        cuts = {("wan1", "down"): 1000.0}
        p, clk = make(Level.FULL)
        p.intervene(verdict(V.LINE_DOWN), None, {})                    # takes the slot
        p.drain_suppressed()
        self.assertEqual(p.intervene(verdict(V.LINE_DOWN), None, {}, cuts, 5.0), [])
        self.assertEqual(p.drain_suppressed(), [])
        p, clk = make(Level.FULL)
        p.backoff_until = clk.t + 60
        self.assertEqual(p.intervene(verdict(V.LINE_DOWN), None, {}, cuts, 5.0), [])
        self.assertEqual(p.drain_suppressed(), [])

    def test_other_wan_not_suppressed(self):
        p, clk, out = self.go(cuts={("wan1", "down"): 999.0}, wan_name="wan2", two=True)
        self.assertEqual([a.params["wan"] for a in out], ["wan2"])
        self.assertEqual(p.drain_suppressed(), [])

    def test_non_rate_verdicts_not_suppressed(self):
        cuts = {("wan1", "down"): 1000.0, ("wan1", "up"): 1000.0}
        p, clk, out = self.go(V.HOME_UPLOADER, cuts, target="10.0.1.2")
        self.assertEqual([a.kind for a in out], [K.HOST_BULK])
        self.assertEqual(p.drain_suppressed(), [])

    def test_allowed_after_settle_and_zero_disables(self):
        p, clk, out = self.go(cuts={("wan1", "down"): 995.0})        # age 5.0 >= settle 5.0
        self.assertEqual([a.kind for a in out], [K.RATE_CUT])
        p, clk, out = self.go(cuts={("wan1", "down"): 1000.0}, settle=0)
        self.assertEqual([a.kind for a in out], [K.RATE_CUT])
        self.assertEqual(p.drain_suppressed(), [])

    def test_suppression_keeps_slot_ids_and_backoff(self):
        p, clk = make(Level.FULL)
        cuts = {("wan1", "down"): 1000.0}
        for _ in range(3):
            self.assertEqual(p.intervene(verdict(V.LINE_DOWN), None, {}, cuts, 5.0), [])
        self.assertEqual(len(p.drain_suppressed()), 3)
        self.assertFalse(p.busy("wan1"))
        self.assertEqual((p.active, p._rollbacks, p.backoff_until), ({}, [], 0.0))
        (a,) = p.intervene(verdict(V.LINE_DOWN), None, {})
        self.assertEqual(a.id, "a1")


if __name__ == "__main__":
    unittest.main()
