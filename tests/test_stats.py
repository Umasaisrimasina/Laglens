import unittest

from laglens.metrics import stats


class StatsTest(unittest.TestCase):
    def test_pct(self):
        self.assertEqual(stats.pct([1, 2, 3, 4, 5], 50), 3)
        self.assertAlmostEqual(stats.pct([10, 20], 95), 19.5)  # 10 + 10*0.95
        self.assertEqual(stats.pct([7], 99), 7)
        with self.assertRaises(ValueError):
            stats.pct([], 50)

    def test_added_latency(self):
        # loaded p50 = 60, idle median = 20 -> 40
        self.assertEqual(stats.added_latency([50, 60, 70], [10, 20, 30], 50), 40)

    def test_jitter_and_loss(self):
        self.assertAlmostEqual(stats.jitter([10, 14, 12]), 3.0)  # (4+2)/2
        self.assertEqual(stats.jitter([10]), 0.0)
        self.assertAlmostEqual(stats.loss_pct(200, 190), 5.0)
        self.assertEqual(stats.loss_pct(0, 0), 0.0)

    def test_jain(self):
        self.assertAlmostEqual(stats.jain([1, 1, 1]), 1.0)
        self.assertAlmostEqual(stats.jain([1, 0, 0]), 1 / 3)
        self.assertAlmostEqual(stats.jain([3, 1]), 16 / 20)  # 16 / (2*10)

    def test_settle_time(self):
        # 1 sample/s, step at t=10. Slow until t=13, then fine through t=20.
        rtts = {10: 200, 11: 150, 12: 90, 13: 80}
        series = [(float(t), float(rtts.get(t, 40))) for t in range(0, 21)]
        # limit 50: first compliant sample t=14; holds 5 s -> reached at t=19
        self.assertEqual(stats.settle_time(series, 10.0, 50.0, 5.0), 4.0)
        # never within limit
        self.assertIsNone(stats.settle_time(series, 10.0, 10.0, 5.0))
        # series ends before the hold time elapses
        self.assertIsNone(stats.settle_time(series[:17], 10.0, 50.0, 5.0))

    def test_rpm_and_mape(self):
        self.assertEqual(stats.rpm(100), 600)
        self.assertAlmostEqual(stats.mape([90, 120], [100, 100]), 15.0)
        with self.assertRaises(ValueError):
            stats.mape([1], [0])


if __name__ == "__main__":
    unittest.main()
