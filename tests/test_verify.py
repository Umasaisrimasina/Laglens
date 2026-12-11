import math
import unittest

from laglens.act.verify import Verifier
from laglens.core.config import VerifyCfg
from laglens.core.contracts import Action, ActionKind, Flow, Sample


def action(kind=ActionKind.RATE_CUT):
    return Action("a1", kind, {}, {}, created_ts=0.0)


def sample(ts, bulk_kbps=0.0):
    f = Flow("tcp|10.0.1.2|1|1.1.1.1|2", "tcp", 4, "10.0.1.2", 1, "1.1.1.1", 2,
             kbps_down=bulk_kbps, cls="bulk")
    return Sample(ts, {}, {}, {}, {}, [f])


def run(v, series, bulks=None, start=1):
    """series: list of (ts, metric or None). Returns all results."""
    res = []
    m = {}
    for i, (ts, val) in enumerate(series):
        m["v"] = val
        res += v.tick(sample(ts, bulks[i] if bulks else 0.0), lambda s: m["v"])
    return res


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self.cfg = VerifyCfg(after_s=10)

    def v(self, a=None, before=100.0, bulk=0.0):
        v = Verifier(self.cfg)
        v.start(a or action(), before, bulk)
        return v

    def test_keep_on_improvement(self):
        r = run(self.v(), [(5, 90), (10, 70)])
        self.assertEqual([x.outcome for x in r], ["keep"])
        self.assertEqual(r[0].after_ms, 80)

    def test_rollback_without_improvement(self):
        r = run(self.v(), [(5, 95), (10, 90)])
        self.assertEqual(r[0].outcome, "rollback")
        self.assertEqual(r[0].guard, "")

    def test_keep_when_under_ok_ms(self):
        r = run(self.v(before=12.0), [(5, 9), (10, 8)])
        self.assertEqual(r[0].outcome, "keep")

    def test_no_result_before_deadline(self):
        self.assertEqual(run(self.v(), [(3, 1), (9.9, 1)]), [])

    def test_bulk_guard_rolls_back_even_if_latency_good(self):
        r = run(self.v(bulk=1000.0), [(5, 5), (10, 5)], bulks=[300, 300])
        self.assertEqual(r[0].outcome, "rollback")
        self.assertIn("bulk", r[0].guard)

    def test_bulk_ok_keeps(self):
        r = run(self.v(bulk=1000.0), [(5, 5), (10, 5)], bulks=[800, 800])
        self.assertEqual(r[0].outcome, "keep")

    def test_boost_skips_bulk_guard(self):
        v = self.v(action(ActionKind.BOOST), bulk=1000.0)
        r = run(v, [(5, 5), (10, 5)], bulks=[100, 100])
        self.assertEqual(r[0].outcome, "keep")

    def test_missing_samples_extend_once_then_rollback(self):
        v = self.v()
        self.assertEqual(run(v, [(5, None), (10, None), (15, None)]), [])
        self.assertTrue(v.pending("a1"))
        r = run(v, [(20, None)])
        self.assertEqual(r[0].outcome, "rollback")
        self.assertIn("no samples", r[0].guard)
        self.assertTrue(math.isnan(r[0].after_ms))
        self.assertFalse(v.pending("a1"))

    def test_missing_then_samples_in_extension_decides(self):
        v = self.v()
        r = run(v, [(10, None), (15, 50), (20, 50)])
        self.assertEqual(r[0].outcome, "keep")


if __name__ == "__main__":
    unittest.main()

    def test_cancel_forgets_pending(self):
        v = self.v()
        v.cancel("a1")
        self.assertEqual(v.pending(), [])
        self.assertEqual(run(v, [(11, 10.0)]), [])

    def test_guard_skipped_reported_when_no_bulk_samples(self):
        v = self.v(bulk=500.0)
        empty = Sample(11.0, {}, {}, {}, {}, [])
        res = v.tick(empty, lambda s: 10.0)
        self.assertEqual([r.outcome for r in res], ["keep"])
        skipped = v.drain_skipped()
        self.assertEqual([a for a, _ in skipped], ["a1"])
        self.assertEqual(v.drain_skipped(), [])

    def test_no_skip_report_when_guard_ran(self):
        v = self.v(bulk=500.0)
        run(v, [(11, 10.0)], bulks=[500.0])
        self.assertEqual(v.drain_skipped(), [])
