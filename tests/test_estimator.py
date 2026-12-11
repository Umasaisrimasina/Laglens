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


def shared_wan(down, up, dcap, ucap, steps, base_rtt=20.0):
    """Two controllers on one WAN: one shared RTT, per-direction demand and capacity."""
    for _ in range(steps):
        dach, uach = min(down.rate, dcap), min(up.rate, ucap)
        over = max(down.rate / dcap - 1.0, up.rate / ucap - 1.0, 0.0)
        rtt = base_rtt + 300.0 * over
        yield down.update(dach, rtt), up.update(min(uach, up.demand), rtt)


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

    def test_low_demand_below_base_holds_without_drift(self):
        rc = make()
        rc.rate = 50000
        rates = [rc.update(30000, 20.0 + (i % 3)) for i in range(60)]  # light load, tiny jitter
        self.assertEqual(set(rates), {50000})         # no pull toward base_rate without demand

    def test_shipped_configs_can_reach_18_mbps_floor(self):
        from laglens.core import config
        for name in ("lab", "home_pc"):
            w = config.load(f"configs/{name}.json").wans[0]
            rc = RateController(100000, w.shape_frac, w.min_frac, 15, 0.75, 0.9, 1.03)
            self.assertLessEqual(rc.min_rate, 18000)

    def test_grows_under_load_never_above_cap(self):
        # spec change: the cap is shape_frac x line (90000), not the line (docs/02 5.5)
        rc = make()
        for _ in range(200):
            rc.update(rc.rate, 20.0)
            self.assertLessEqual(rc.rate, 90000)
        self.assertEqual(rc.rate, 90000)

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


class DirectionAttributionTest(unittest.TestCase):
    def pair(self, up_demand):
        down = RateController(100000)
        up = RateController(20000)
        up.demand = up_demand           # kbit/s the upload side actually wants to send
        return down, up

    def test_download_drop_leaves_idle_upload_alone(self):
        down, up = self.pair(1500)      # ACK-only upload
        list(shared_wan(down, up, 100000, 20000, 10))
        up0 = up.rate
        list(shared_wan(down, up, 20000, 20000, 30))   # download-only ISP drop
        self.assertLessEqual(down.rate, 20000 * 1.1)
        self.assertEqual(up.rate, up0)
        self.assertEqual(up0, 18000)

    def test_upload_congestion_leaves_download_alone(self):
        down, up = self.pair(1e9)
        for _ in range(5):               # settle both baselines at low delay
            up.update(min(up.rate, 20000), 20.0)
            down.update(1000, 20.0)
        for _ in range(30):
            a_up = min(up.rate, 8000)
            over = max(up.rate / 8000 - 1.0, 0.0)
            rtt = 20.0 + 300.0 * over
            up.update(a_up, rtt)
            down.update(1000, rtt)       # download is nearly idle
        self.assertLessEqual(up.rate, 8000 * 1.1)
        self.assertGreaterEqual(down.rate, down.base_rate * 0.99)   # idle: only base drift

    def test_both_loaded_both_decrease(self):
        down, up = self.pair(1e9)
        list(shared_wan(down, up, 100000, 20000, 5))
        list(shared_wan(down, up, 40000, 8000, 30))
        self.assertLessEqual(down.rate, 40000 * 1.1)
        self.assertLessEqual(up.rate, 8000 * 1.1)

    def test_idle_direction_ignores_lost_probe(self):
        rc = RateController(20000)
        r0 = rc.rate
        rc.update(1000, None)
        self.assertEqual(rc.rate, r0)
        self.assertEqual(rc.state, HOLD)

    def test_download_probes_up_while_upload_unchanged(self):
        down, up = self.pair(1500)
        down.rate = 50000
        list(shared_wan(down, up, 100000, 20000, 40))
        self.assertGreater(down.rate, 50000)
        self.assertEqual(up.rate, 18000)


def run(rc, cap, ticks, demand=1e9, base_rtt=20.0):
    """Drive rc against a toy link of `cap` kbit; return the list of rates."""
    out = []
    for _ in range(ticks):
        achieved = min(rc.rate, cap, demand)
        rtt = base_rtt + 300.0 * max(0.0, rc.rate / cap - 1.0)
        out.append(rc.update(achieved, rtt))
    return out


def probes(rates, cap, margin=1.15):
    """Number of separate excursions above cap*margin."""
    n, above = 0, False
    for r in rates:
        if r > cap * margin and not above:
            n += 1
        above = r > cap * margin
    return n


class RecoveryTest(unittest.TestCase):
    def settled_then_drop(self, cap=20000):
        rc = make()
        run(rc, 100000, 20)
        run(rc, cap, 15)
        return rc

    def test_sustained_drop_stays_near_capacity_with_bounded_probes(self):
        rc = self.settled_then_drop()
        rates = run(rc, 20000, 600)                  # load continues for 10 minutes
        self.assertLessEqual(max(rates[:30]), 20000 * 1.15)     # after the drop settles
        self.assertLessEqual(probes(rates, 20000), 4)          # rare, backed-off probes
        self.assertGreaterEqual(min(rates), 20000 * 0.6)
        changes = sum(1 for a, b in zip(rates, rates[1:]) if a != b)
        self.assertLess(changes, 0.5 * len(rates))             # no continuous oscillation
        self.assertIsNotNone(rc.ceiling)
        self.assertLessEqual(rc.ceiling, 20000 * 1.2)

    def test_drop_then_idle_does_not_climb(self):
        rc = self.settled_then_drop()
        held = rc.rate
        rates = run(rc, 20000, 120, demand=1500)     # ACK-only traffic, load < attr_load
        self.assertEqual(set(rates), {int(held)})
        rates = run(rc, 20000, 120, demand=0.5 * 20000)   # real but low demand (load 0.5/0.9)
        self.assertLessEqual(max(rates), int(held))

    def test_genuine_recovery_found_by_bounded_probing_under_load(self):
        rc = self.settled_then_drop()
        run(rc, 20000, 100)
        rates = run(rc, 100000, 400)                 # the line really is back at 100 Mbps
        self.assertGreaterEqual(rates[-1], 0.9 * 100000)
        self.assertLessEqual(max(rates), 90000)      # capped at shape_frac x line
        # growth is bounded per step, never a jump to the stale nominal rate
        for a, b in zip(rates, rates[1:]):
            self.assertLessEqual(b, a * 1.03 + 1)

    def test_recovery_needs_demand(self):
        rc = self.settled_then_drop()
        run(rc, 20000, 100)
        held = rc.rate
        rates = run(rc, 100000, 300, demand=3000)    # capacity is back but nobody uses it
        self.assertEqual(set(rates), {int(held)})

    def test_repeated_congestion_backs_off_exponentially(self):
        rc = self.settled_then_drop()
        run(rc, 20000, 40)
        starts, last = [], None
        for t in range(1200):
            r = run(rc, 20000, 1)[0]
            if r > 20000 * 1.0 and last is not None and last <= 20000 and not starts[-1:] == [t]:
                starts.append(t)
            last = r
        gaps = [b - a for a, b in zip(starts, starts[1:])]
        self.assertGreaterEqual(len(starts), 3)
        self.assertTrue(all(g2 >= g1 for g1, g2 in zip(gaps, gaps[1:])), gaps)
        self.assertGreater(gaps[-1], gaps[0])

    def test_external_cut_is_kept_and_not_undone_under_load(self):
        rc = self.settled_then_drop()
        run(rc, 20000, 60)
        rc.notify_external(14981, congested=True)    # policy cut, verified and kept
        rates = run(rc, 20000, 29)
        self.assertLessEqual(max(rates), 14981)      # no climb inside the back-off window
        self.assertLessEqual(rc.ceiling, 14981)

    def test_external_rollback_keeps_ceiling(self):
        rc = self.settled_then_drop()
        c = rc.ceiling
        rc.notify_external(c * 1.5, congested=False)  # rollback restored an older, higher rate
        self.assertEqual(rc.ceiling, c)
        self.assertEqual(rc.rate, c * 1.5)

    def test_recovery_after_long_drop_is_bounded_by_probe_wait_max(self):
        rc = self.settled_then_drop()
        run(rc, 20000, 700)                          # long outage: back-off at its maximum
        rates = run(rc, 100000, rc.probe_wait_max + 400)
        self.assertGreaterEqual(rates[-1], 0.9 * 100000)


class HeadroomCapTest(unittest.TestCase):
    CAP = 90000

    def test_steady_clean_load_never_exceeds_cap(self):
        rc = make()
        for _ in range(500):
            self.assertLessEqual(rc.update(rc.rate, 20.0), self.CAP)
        self.assertEqual(rc.rate, self.CAP)

    def test_probe_never_exceeds_cap_even_with_margin(self):
        rc = make()
        rc.rate = 80000
        rc.ceiling = 85000                           # 85000 * 1.2 = 102000 > cap
        rc._wait = 0
        rates = [rc.update(rc.rate, 20.0) for _ in range(300)]
        self.assertLessEqual(max(rates), self.CAP)
        self.assertEqual(rc.ceiling, self.CAP)       # probe accepted up to the cap only

    def test_notify_external_above_cap_is_clamped(self):
        rc = make()
        rc.notify_external(100000, congested=False)
        self.assertEqual(rc.rate, self.CAP)
        rc.notify_external(95000, congested=True)
        self.assertLessEqual(rc.ceiling, self.CAP)

    def test_ceiling_recovers_to_cap_after_snap_and_restore(self):
        rc = make()
        run(rc, 100000, 20)
        run(rc, 20000, 30)                           # CUSUM snap, low ceiling learned
        self.assertLessEqual(rc.ceiling, 20000 * 1.2)
        rates = run(rc, 100000, rc.probe_wait_max + 600)   # line restored, clean loaded probing
        self.assertEqual(rc.ceiling, self.CAP)
        self.assertEqual(rates[-1], self.CAP)
        self.assertLessEqual(max(rates), self.CAP)

    def test_failed_probe_returns_to_ceiling_with_backoff(self):
        rc = make()
        rc.update(1000, 20.0)                        # establish the RTT baseline
        rc.ceiling = 50000
        rc.rate = 55000                              # probing above the ceiling
        rc._wait = 0
        rc.update(55000, 20.0 + 40.0)                # delay jump: probe fails
        self.assertLessEqual(rc.rate, 50000)         # back at or below the last good rate
        self.assertEqual(rc._level, 1)
        self.assertEqual(rc._wait, rc.probe_wait)
        self.assertEqual(rc.ceiling, 50000)


class ConfigCapTest(unittest.TestCase):
    def test_config_rejects_min_frac_above_shape_frac(self):
        import json
        from laglens.core import config
        with open("configs/lab.json") as fh:
            d = json.load(fh)
        d["wans"][0]["min_frac"] = 0.95
        with self.assertRaisesRegex(config.ConfigError, "min_frac"):
            config.from_dict(d)
