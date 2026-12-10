import unittest

from laglens.parsers.ping import parse_ping
from tests._fx import read, real


class PingTest(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(parse_ping(read("synthetic_ping.txt")), 21.4)

    def test_lost(self):
        self.assertIsNone(parse_ping(read("synthetic_ping_lost.txt")))
        self.assertIsNone(parse_ping(""))

    def test_sub_ms(self):
        self.assertEqual(parse_ping("64 bytes from x: icmp_seq=1 ttl=64 time=0.052 ms"), 0.052)

    def test_real(self):
        files = real("real_ping_*")
        if not files:
            self.skipTest("no fixtures/real_ping_*")
        for p in files:
            with open(p) as f:
                r = parse_ping(f.read())
            self.assertTrue(r is None or r > 0, p)
