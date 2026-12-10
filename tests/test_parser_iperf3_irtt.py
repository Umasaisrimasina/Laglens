import json
import unittest

from laglens.parsers.iperf3 import parse_iperf3_goodput_mbps
from laglens.parsers.irtt import parse_irtt_rtts_ms


class Iperf3Test(unittest.TestCase):
    def test_received(self):
        j = json.dumps({"end": {"sum_sent": {"bits_per_second": 9.9e6},
                                "sum_received": {"bits_per_second": 9.5e6}}})
        self.assertAlmostEqual(parse_iperf3_goodput_mbps(j), 9.5)

    def test_sent_fallback_and_bad(self):
        j = json.dumps({"end": {"sum": {"bits_per_second": 1}, "sum_sent": {"bits_per_second": 2e6}}})
        self.assertAlmostEqual(parse_iperf3_goodput_mbps(j), 2.0)
        self.assertIsNone(parse_iperf3_goodput_mbps("{}"))
        self.assertIsNone(parse_iperf3_goodput_mbps("oops"))
        self.assertIsNone(parse_iperf3_goodput_mbps('{"error":"unable to connect"}'))


class IrttTest(unittest.TestCase):
    def test_rtts(self):
        j = json.dumps({"round_trips": [
            {"seqno": 0, "delay": {"rtt": 21400000, "send": 10000000, "receive": 11400000}},
            {"seqno": 1, "lost": "true"},
            {"seqno": 2, "delay": {"rtt": 30500000}},
        ]})
        self.assertEqual(parse_irtt_rtts_ms(j), [21.4, 30.5])

    def test_bad(self):
        self.assertEqual(parse_irtt_rtts_ms("nope"), [])
        self.assertEqual(parse_irtt_rtts_ms("{}"), [])
