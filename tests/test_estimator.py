import unittest

from laglens.brain.estimator import DECREASE, HOLD, RateController


def make():
    return RateController(100000, shape_frac=0.9, min_frac=0.1, delay_thr_ms=15,
                          load_thr=0.75, dec=0.9, inc=1.03)


def link(rate_kbit, cap_kbit, base_rtt=20.0):
    """Toy link: achieved = min(rate, cap); RTT grows with how far rate exceeds cap."""
    achieved = min(rate_kbit, cap_kbit)
    over = max(0.0, rate_kbit / cap_kbit - 1.0)
    return achieved, base_rtt + 300.0 * over


class EstimatorTest(unittest.TestCase):
    def test_step_100_to_20_converges(self):
        rc = make()
        for _ in range(10):                      # settle on the 100 Mbps line
            rc.update(*link(rc.rate, 100000))
        entered = None
        for step in range(1, 11):                # line drops to 20 Mbps
            rc.update(*link(rc.rate, 20000))
            if entered is None and abs(rc.rate - 18000) <= 0.1 * 18000:
                entered = step
        self.assertIsNotNone(entered)
        self.assertLessEqual(entered, 5)
        # and it stays close to the new line afterwards
        self.assertLessEqual(rc.rate, 20000 * 1.1)
        self.assertGreaterEqual(rc.rate, 18000 * 0.9)

    def test_flat_trace_no_oscillation(self):
        rc = make()
        start = rc.rate
        rates = [rc.update(30000, 20.0 + (i % 3)) for i in range(60)]  # low load, tiny jitter
        for r in rates:
            self.assertLessEqual(abs(r - start), 0.1 * start)

    def test_flat_trace_below_base_drifts_up_without_oscillation(self):
        rc = make()
        rc.rate = 50000
        rates = [rc.update(30000, 20.0 + (i % 3)) for i in range(60)]  # light load, tiny jitter
        self.assertEqual(rates, sorted(rates))        # never cut
        self.assertLessEqual(rates[-1], rc.base_rate)

    def test_shipped_configs_can_reach_18_mbps_floor(self):
        from laglens.core import config
        for name in ("lab", "home_pc"):
            w = config.load(f"configs/{name}.json").wans[0]
            rc = RateController(100000, w.shape_frac, w.min_frac, 15, 0.75, 0.9, 1.03)
            self.assertLessEqual(rc.min_rate, 18000)

    def test_grows_under_load_never_above_line(self):
        rc = make()
        for _ in range(200):
            rc.update(rc.rate, 20.0)
        self.assertEqual(rc.rate, 100000)

    def test_bufferbloat_cuts_and_respects_floor(self):
        rc = make()
        r0 = rc.rate
        rc.update(r0, 20.0)
        rc.update(r0, 45.0)
        self.assertEqual(rc.state, DECREASE)
        for _ in range(100):
            rc.update(1000, 500.0)
        self.assertGreaterEqual(rc.rate, 10000)

    def test_lost_probe_cuts_once_then_holds(self):
        rc = make()
        rc.update(50000, 20.0)
        r0 = rc.rate
        r1 = rc.update(50000, None)
        self.assertEqual(r1, int(r0 * 0.9))
        self.assertEqual(rc.update(50000, None), r1)
        self.assertEqual(rc.state, HOLD)


if __name__ == "__main__":
    unittest.main()
