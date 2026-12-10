import re
import unittest

from laglens.brain.report import advice, lag_report
from laglens.core.contracts import Action, ActionKind, Verdict, VerdictKind, VerifyResult

NAMES = {"10.0.1.3": "the laptop", "00:00:5e:00:53:03": "the TV", "wan1": "Jio"}
ACTIONS = [None] + [Action("a1", k, {"ip": "10.0.1.3", "mac": "00:00:5e:00:53:03",
                                     "rate_kbit": 18000, "direction": "download", "weight": 64},
                           {}, created_ts=1.8e9) for k in ActionKind]


class ReportTest(unittest.TestCase):
    def test_every_verdict_by_outcome(self):
        results = [None] + [VerifyResult("a1", o, 180, 22, "bulk throughput fell below 50%")
                            for o in ("keep", "rollback", "expired")]
        count = 0
        for kind in VerdictKind:
            v = Verdict(kind, wan="wan1", target="10.0.1.3", metric_ms=180)
            for a in ACTIONS:
                for r in results:
                    s = lag_report(v, a, r, NAMES, ts=1.8e9)
                    count += 1
                    self.assertNotRegex(s, r"[{}]")
                    self.assertRegex(s, r"^\d\d:\d\d \u00b7 ")
                    self.assertTrue(re.search(r"\d", s[8:]), s)
        self.assertEqual(count, 6 * 7 * 4)

    def test_example_sentence(self):
        v = Verdict(VerdictKind.HOME_UPLOADER, wan="wan1", target="10.0.1.3", metric_ms=180)
        a = Action("a1", ActionKind.HOST_BULK, {"ip": "10.0.1.3"}, {})
        s = lag_report(v, a, VerifyResult("a1", "keep", 180, 22), NAMES, ts=1.8e9)
        self.assertIn("(+180 ms)", s)
        self.assertIn("the laptop", s)
        self.assertTrue(s.endswith("+22 ms (was +180 ms), kept."))

    def test_wifi_advice(self):
        v = Verdict(VerdictKind.WIFI_STATION, target="00:00:5e:00:53:03", metric_ms=40)
        self.assertIn("Move the TV to 5 GHz", advice(v, NAMES))
        self.assertEqual(advice(Verdict(VerdictKind.LINE_DOWN)), "")


if __name__ == "__main__":
    unittest.main()
