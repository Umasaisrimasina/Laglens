import unittest

from laglens.parsers.iw import airtime_shares, parse_iw_station_dump
from tests._fx import read, real


class IwTest(unittest.TestCase):
    def test_synthetic(self):
        st = parse_iw_station_dump(read("synthetic_iw_station_dump.txt"))
        self.assertEqual(len(st), 2)
        a, b = st
        self.assertEqual(a.mac, "00:00:5e:00:53:01")
        self.assertEqual((a.signal_dbm, a.tx_bitrate_mbps, a.tx_packets, a.tx_retries, a.tx_failed,
                          a.tx_duration_us, a.airtime_weight),
                         (-48, 866.7, 70000, 350, 2, 1520000, 256))
        self.assertEqual((b.mac, b.signal_dbm, b.tx_bitrate_mbps, b.tx_retries, b.tx_duration_us),
                         ("00:00:5e:00:53:03", -71, 1.0, 9100, 48700000))

    def test_hog_share(self):
        sh = airtime_shares(parse_iw_station_dump(read("synthetic_iw_station_dump.txt")))
        self.assertAlmostEqual(sh["00:00:5e:00:53:03"], 0.97, delta=0.01)

    def test_empty(self):
        self.assertEqual(parse_iw_station_dump(""), [])
        self.assertEqual(airtime_shares([]), {})

    def test_real(self):
        files = real("real_iw_*")
        if not files:
            self.skipTest("no fixtures/real_iw_*")
        for p in files:
            with open(p) as f:
                self.assertGreaterEqual(len(parse_iw_station_dump(f.read())), 1, p)
