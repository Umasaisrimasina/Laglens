import unittest

from laglens.brain.locator import RuleLocator
from laglens.core import config
from laglens.core.contracts import (DeviceStats, Flow, Sample, Station, VerdictKind,
                                    WanStats)

CFG = config.load("configs/lab.json")
RATES = {"wan1": {"down": 90000, "up": 18000}}
GOOD, BAD = "00:00:5e:00:53:01", "00:00:5e:00:53:03"


def stations():
    return {
        GOOD: Station(GOOD, -48, 866.0, 70000, 350, 2, 100000, 256),
        BAD: Station(BAD, -70, 6.0, 24000, 9100, 340, 900000, 256),
    }


def flow(ip, kbps_up):
    return Flow(key=f"tcp|{ip}|1|203.0.113.5|443", proto="tcp", family=4, lan_ip=ip,
                lan_port=1, remote_ip="203.0.113.5", remote_port=443, kbps_up=kbps_up)


def sample(ts, wan_rtt=20.0, dev_rtt=2.0, rx=1e6, tx=1e6, st=None, flows=()):
    return Sample(ts=ts, wans={"wan1": WanStats("wan1", rx, tx, wan_rtt)},
                  devices={"call-laptop": DeviceStats("call-laptop", "10.0.1.2", dev_rtt)},
                  tins={}, stations=st or {}, flows=list(flows))


class LocatorTest(unittest.TestCase):
    def verdict(self, **kw):
        loc = RuleLocator(CFG)
        for t in range(5):
            loc.locate(sample(t), RATES)          # healthy baseline
        return loc.locate(sample(10, **kw), RATES)

    def test_none_when_healthy(self):
        self.assertEqual(self.verdict().kind, VerdictKind.NONE)

    def test_wifi_station_culprit(self):
        v = self.verdict(dev_rtt=40.0, st=stations())
        self.assertEqual((v.kind, v.target), (VerdictKind.WIFI_STATION, BAD))

    def test_wifi_without_station_data_lower_confidence(self):
        v = self.verdict(dev_rtt=40.0)
        self.assertEqual((v.kind, v.target), (VerdictKind.WIFI_STATION, ""))
        self.assertLessEqual(v.confidence, 0.5)  # capped at half of the with-stations value

    def test_line_down(self):
        v = self.verdict(wan_rtt=80.0, rx=88e6)
        self.assertEqual(v.kind, VerdictKind.LINE_DOWN)
        self.assertAlmostEqual(v.metric_ms, 60.0)
        self.assertEqual(v.confidence, 1.0)

    def test_line_up_and_home_uploader(self):
        spread = [flow("10.0.1.2", 5000), flow("10.0.1.3", 5000), flow("10.0.1.4", 5000)]
        v = self.verdict(wan_rtt=80.0, tx=17e6, flows=spread)
        self.assertEqual(v.kind, VerdictKind.LINE_UP)
        v = self.verdict(wan_rtt=80.0, tx=17e6, flows=[flow("10.0.1.3", 15000), flow("10.0.1.2", 500)])
        self.assertEqual((v.kind, v.target), (VerdictKind.HOME_UPLOADER, "10.0.1.3"))

    def test_isp_path_low_load(self):
        v = self.verdict(wan_rtt=80.0)
        self.assertEqual(v.kind, VerdictKind.ISP_PATH)

    def test_missing_rtts(self):
        loc = RuleLocator(CFG)
        v = loc.locate(sample(0, wan_rtt=None, dev_rtt=None), RATES)
        self.assertEqual(v.kind, VerdictKind.NONE)
        self.assertIn("wan:wan1", v.evidence["missing"])

    def test_emits_only_on_change(self):
        loc = RuleLocator(CFG)
        out = [loc.update(sample(t), RATES) for t in range(3)]
        out += [loc.update(sample(10 + t, wan_rtt=80.0, rx=88e6), RATES) for t in range(3)]
        emitted = [v.kind for v in out if v]
        self.assertEqual(emitted, [VerdictKind.LINE_DOWN])

    def test_change_and_clear_are_emitted_with_confidence_and_evidence(self):
        loc = RuleLocator(CFG)
        seq = ([sample(t) for t in range(3)]
               + [sample(10 + t, wan_rtt=80.0, rx=88e6) for t in range(2)]
               + [sample(20 + t, wan_rtt=80.0, rx=1e6) for t in range(2)]   # same delay, low load
               + [sample(400 + t) for t in range(2)])                       # back to normal
        out = [v for v in (loc.update(s, RATES) for s in seq) if v]
        self.assertEqual([v.kind for v in out],
                         [VerdictKind.LINE_DOWN, VerdictKind.ISP_PATH, VerdictKind.NONE])
        for v in out[:2]:
            self.assertTrue(0.0 < v.confidence <= 1.0)
            self.assertIn("excess_ms", v.evidence)
            self.assertIn("down_util", v.evidence)


if __name__ == "__main__":
    unittest.main()
