import unittest

from laglens.parsers.tc import parse_cake_json
from tests._fx import read, real


class TcTest(unittest.TestCase):
    def test_synthetic(self):
        tins = parse_cake_json(read("synthetic_tc_cake_ifb.json"))
        self.assertEqual([t.name for t in tins], ["Bulk", "Best Effort", "Video", "Voice"])
        be, voice = tins[1], tins[3]
        self.assertEqual((be.backlog_bytes, be.avg_delay_us, be.peak_delay_us, be.drops, be.bulk_flows),
                         (30280, 6200, 14500, 321, 4))
        self.assertEqual((voice.avg_delay_us, voice.sparse_flows, voice.drops), (150, 2, 0))

    def test_no_cake_or_bad_json(self):
        self.assertEqual(parse_cake_json('[{"kind":"ingress"}]'), [])
        self.assertEqual(parse_cake_json("not json"), [])
        self.assertEqual(parse_cake_json(""), [])

    def test_real(self):
        files = real("real_tc_*")
        if not files:
            self.skipTest("no fixtures/real_tc_*")
        for p in files:
            with open(p) as f:
                tins = parse_cake_json(f.read())
            self.assertEqual(len(tins), 4, p)
