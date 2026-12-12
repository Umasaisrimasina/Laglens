import time
import unittest

from laglens.act.enforcer import Enforcer
from laglens.brain.classifier import RuleClassifier
from laglens.core import config
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell
from laglens.sense.collector import Collector
from tests._fx import read

CFG = config.load("configs/lab.json")
CFG.interval_s = 0.3
CFG.wifi.iface = "wlan0"

CT = read("synthetic_conntrack.txt")


class FakeShell:
    """Maps a command prefix to text; '' for anything else (like Shell.read on failure)."""

    def __init__(self):
        self.out = {}
        self.delay = {}
        self.calls = []

    def read(self, argv):
        self.calls.append(argv)
        d = self.delay.get(argv[0] + ":" + argv[-1], 0)
        if d:
            time.sleep(d)
        for k, v in self.out.items():
            if argv[0] == k or argv[-1] == k:
                return v
        return ""


def make(fake, tick):
    fake.out.update({
        "ping": read("synthetic_ping.txt"),
        "tc": read("synthetic_tc_cake_ifb.json"),
        "iw": read("synthetic_iw_station_dump.txt"),
        "conntrack": CT,
        "cat": "1000000\n2000000\n",
    })
    t = [1000.0]
    c = Collector(CFG, fake, clock=lambda: t[0], decision_log=DecisionLog("/dev/null"),
                  cpu_seconds=lambda: None)
    return c, t


class CollectorTest(unittest.TestCase):
    def test_rates_from_two_samples(self):
        f = FakeShell()
        c, t = make(f, None)
        s1 = c.sample()
        self.assertEqual(s1.wans["wan1"].rx_bps, 0.0)
        f.out["cat"] = "2250000\n2500000\n"
        f.out["conntrack"] = CT.replace("bytes=304000", "bytes=1304000", 1)
        t[0] += 2.0
        s = c.sample()
        w = s.wans["wan1"]
        self.assertAlmostEqual(w.rx_bps, 1250000 * 8 / 2)
        self.assertAlmostEqual(w.tx_bps, 500000 * 8 / 2)
        self.assertEqual(w.rtt_ms, 21.4)
        self.assertEqual(len(s.stations), 2)
        self.assertTrue(s.tins["r1"] and s.tins["ifb-r1"])
        self.assertEqual(len(s.flows), 4)
        voice = [x for x in s.flows if x.remote_port == 19305][0]
        self.assertAlmostEqual(voice.kbps_up, 1000000 * 8 / 2 / 1000)
        self.assertEqual(voice.duration_s, 2.0)
        self.assertEqual(voice.busy_frac, 1.0)
        c.close()

    def test_ping_failure_logs_error_event(self):
        f = FakeShell()
        c, t = make(f, None)
        f.out["ping"] = ""
        t[0] += 10
        c.sample()
        errs = [e for e in c.dlog.tail() if e["type"] == "error" and e["source"].startswith(("ping:", "dev:"))]
        self.assertTrue(errs)
        c.close()

    def test_loss_window(self):
        f = FakeShell()
        c, t = make(f, None)
        c.sample()
        f.out["ping"] = read("synthetic_ping_lost.txt")
        for _ in range(3):
            t[0] += 1
            s = c.sample()
        self.assertIsNone(s.wans["wan1"].rtt_ms)
        self.assertAlmostEqual(s.wans["wan1"].loss, 3 / 4)
        c.close()

    def test_failing_source_none_and_one_error_per_minute(self):
        f = FakeShell()
        c, t = make(f, None)
        f.out["cat"] = ""
        f.out["iw"] = ""
        for _ in range(3):
            t[0] += 10
            s = c.sample()
        self.assertIsNone(s.wans["wan1"].rx_bps)
        self.assertEqual(s.stations, {})
        self.assertTrue(s.flows)   # other sources still work
        errs = [e for e in c.dlog.tail() if e["type"] == "error" and e["source"] == "iw"]
        self.assertEqual(len(errs), 1)
        t[0] += 60
        c.sample()
        errs = [e for e in c.dlog.tail() if e["type"] == "error" and e["source"] == "iw"]
        self.assertEqual(len(errs), 2)
        c.close()

    def test_probes_concurrent_no_stall(self):
        f = FakeShell()
        c, t = make(f, None)
        f.delay["ping:10.0.3.2"] = 3.0     # WAN probe hangs
        t0 = time.time()
        s = c.sample()
        self.assertLess(time.time() - t0, 1.5)
        self.assertIsNone(s.wans["wan1"].rtt_ms)
        self.assertEqual(s.devices["call-laptop"].rtt_ms, 21.4)
        c.close()


def _download_ct(reply_bytes, orig_bytes):
    """Accounting-style conntrack for a 4-flow TCP download from 10.0.1.2 (bytes=/packets=)."""
    rows = []
    for i in range(4):
        sport = 40001 + i
        rows.append(
            "ipv4     2 tcp      6 431999 ESTABLISHED "
            f"src=10.0.1.2 dst=203.0.113.50 sport={sport} dport=443 "
            f"packets={orig_bytes // 100} bytes={orig_bytes} "
            f"src=203.0.113.50 dst=10.0.1.2 sport=443 dport={sport} "
            f"packets={reply_bytes // 1400} bytes={reply_bytes} [ASSURED] mark=0 use=1")
    return "\n".join(rows) + "\n"


class BulkClassificationTest(unittest.TestCase):
    """Accounting-on conntrack (byte/packet deltas) -> sustained 4-flow download = bulk -> bulk4."""

    def test_sustained_download_is_bulk_and_marks_bulk4(self):
        f = FakeShell()
        c, t = make(f, None)
        f.out["conntrack"] = _download_ct(1_000_000, 50_000)
        c.sample()                                   # first sample seeds the counters
        # +20 s with ~20 MB more downloaded per flow -> kbps_down ~ 8000, busy_frac 1.0, dt > 15
        f.out["conntrack"] = _download_ct(21_000_000, 1_000_000)
        t[0] += 20.0
        s = c.sample()
        flows = [x for x in s.flows if x.remote_port == 443]
        self.assertEqual(len(flows), 4)
        rules = RuleClassifier()
        for fl in flows:
            self.assertGreater(fl.kbps_down, 5000)
            self.assertGreaterEqual(fl.busy_frac, 0.9)
            self.assertGreater(fl.duration_s, 15)
            cls, _, abstained = rules.predict(fl)
            self.assertEqual(cls, "bulk")
            self.assertFalse(abstained)
            fl.cls, fl.abstained = cls, abstained
        c.close()

        enf = Enforcer(CFG, Shell(dry_run=True), DecisionLog("/dev/null"))
        self.assertEqual(enf.mark_flows(flows), 4)
        self.assertIn("bulk4", enf.last_marks_script)


if __name__ == "__main__":
    unittest.main()
