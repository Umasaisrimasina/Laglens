import csv
import os
import re
import tempfile
import unittest
from types import SimpleNamespace

from laglens.brain.classifier import FEATURE_NAMES, features
from laglens.core.contracts import Flow
from ml import record_flows as rf

ROOT = os.path.join(os.path.dirname(__file__), "..")


def flow(proto="udp", rport=19305, family=4, **kw):
    return Flow(key=f"{proto}|10.0.1.2|40000|203.0.113.5|{rport}", proto=proto, family=family,
                lan_ip="10.0.1.2", lan_port=40000, remote_ip="203.0.113.5",
                remote_port=rport, **kw)


class FakeCollector:
    def __init__(self, flows):
        self.cfg = SimpleNamespace(interval_s=1.0)
        self.flows, self.t = flows, 100.0

    def sample(self):
        self.t += 1
        return SimpleNamespace(ts=self.t, flows=self.flows)


class ColumnsTest(unittest.TestCase):
    def test_columns_match_docs_section_8(self):
        with open(_doc02()) as fh:
            text = fh.read()
        m = re.search(r"session_id, ts, label.*?busy_frac", text, re.S)
        self.assertIsNotNone(m)
        doc = [c.strip() for c in re.sub(r"\(.*?\)", "", m.group(0)).replace("\n", " ").split(",")]
        self.assertEqual(rf.COLUMNS, doc)

    def test_every_classifier_feature_has_a_column(self):
        for n in FEATURE_NAMES:
            self.assertIn(rf.CSV_FOR.get(n, n), rf.COLUMNS)


def _doc02():
    import glob
    return glob.glob(os.path.join(ROOT, "docs", "02*.md"))[0]


class RowTest(unittest.TestCase):
    def test_row_uses_features_function(self):
        f = flow(kbps_up=64.0, kbps_down=60.0, pps_up=50.0, pps_down=49.0,
                 size_up=160.0, size_down=158.0, duration_s=12.0, busy_frac=0.1)
        row = rf.flow_row(f, "voice-01", 123.4567, "voice", "generator")
        self.assertEqual(list(row), rf.COLUMNS)
        feats = features(f)
        for n in FEATURE_NAMES:
            self.assertEqual(row[rf.CSV_FOR.get(n, n)], feats[n])
        self.assertEqual((row["proto_udp"], row["rport_rtc"], row["rport_443"], row["family"]),
                         (1.0, 1, 0, 4))
        self.assertEqual(row["ts"], 123.457)

    def test_port_flags(self):
        r = rf.flow_row(flow("tcp", 443, family=6), "s", 1, "video", "generator")
        self.assertEqual((r["proto_udp"], r["rport_rtc"], r["rport_443"], r["family"]),
                         (0.0, 0, 1, 6))
        self.assertEqual(rf.flow_row(flow("udp", 3478), "s", 1, "voice", "app")["rport_rtc"], 1)
        self.assertEqual(rf.flow_row(flow("udp", 40000), "s", 1, "voice", "app")["rport_rtc"], 0)


class RecordTest(unittest.TestCase):
    def test_record_writes_header_once_and_skips_first_sample(self):
        coll = FakeCollector([flow(kbps_up=1.0), flow("tcp", 443, kbps_down=5000.0)])
        clock = iter(range(0, 1000))
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "sub", "flows.csv")
            n1 = rf.record(coll, "s1", "video", "generator", 4, out,
                           sleep=lambda s: None, clock=lambda: next(clock))
            n2 = rf.record(coll, "s2", "video", "generator", 2, out,
                           sleep=lambda s: None, clock=lambda: next(clock))
            with open(out, newline="") as fh:
                rows = list(csv.DictReader(fh))
        self.assertGreater(n1, 0)
        self.assertEqual(len(rows), n1 + n2)
        self.assertEqual(list(rows[0]), rf.COLUMNS)
        self.assertEqual({r["session_id"] for r in rows}, {"s1", "s2"})

    def test_lan_ip_filter(self):
        coll = FakeCollector([flow()])
        clock = iter(range(0, 1000))
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "f.csv")
            n = rf.record(coll, "s", "voice", "generator", 4, out, lan_ip="10.9.9.9",
                          sleep=lambda s: None, clock=lambda: next(clock))
        self.assertEqual(n, 0)


if __name__ == "__main__":
    unittest.main()
