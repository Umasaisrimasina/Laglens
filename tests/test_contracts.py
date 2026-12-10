import unittest

from laglens.core import contracts as c


class ContractsTest(unittest.TestCase):
    def test_build_one_of_each(self):
        caps = c.Capabilities(c.Level.FULL, True, True, True, True, True, True, True)
        wan = c.WanStats("wan1", 1e6, 2e5, 12.5)
        dev = c.DeviceStats("pc", "10.0.1.2", None)
        tin = c.Tin("Voice", 1, 0, 10, 5, 2, 0, 0)
        st = c.Station("aa:bb:cc:dd:ee:ff", -50, 144.4, 100, 3, 0, None, None)
        flow = c.Flow("udp|10.0.1.2|51820|142.250.82.10|19305", "udp", 4,
                      "10.0.1.2", 51820, "142.250.82.10", 19305)
        sample = c.Sample(1.0, {"wan1": wan}, {"pc": dev}, {"wan1": [tin]},
                          {st.mac: st}, [flow])
        verdict = c.Verdict(c.VerdictKind.LINE_DOWN, wan="wan1", confidence=0.9)
        action = c.Action("a1", c.ActionKind.RATE_CUT, {"rate": 1}, {"rate": 2},
                          verdict=verdict)
        result = c.VerifyResult("a1", "keep", 80.0, 20.0)
        self.assertEqual(caps.level, "FULL")
        self.assertEqual(sample.flows[0].family, 4)
        self.assertEqual(action.verdict.kind, c.VerdictKind.LINE_DOWN)
        self.assertEqual(result.outcome, "keep")

    def test_constants(self):
        self.assertEqual(c.DSCP["voice"], 46)
        self.assertEqual(c.DSCP_NAME[c.DSCP["video"]], "af41")
        self.assertEqual(len(c.CAKE_TINS_DIFFSERV4), 4)
        self.assertEqual(c.TrafficClass.BEST_EFFORT.value, "best_effort")


if __name__ == "__main__":
    unittest.main()
