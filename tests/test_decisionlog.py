import json
import os
import tempfile
import unittest
import warnings

from laglens.core.decisionlog import DecisionLog

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "fixtures", "sample_decisions.jsonl")


def load_fixture():
    with open(FIXTURE, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class DecisionLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "decisions.jsonl")

    def test_round_trip_fixture(self):
        events = load_fixture()
        self.assertGreater(len(events), 0)
        log = DecisionLog(self.path)
        for e in events:
            fields = {k: v for k, v in e.items() if k != "type"}
            log.write(e["type"], **fields)
        with open(self.path, encoding="utf-8") as f:
            on_disk = [json.loads(line) for line in f]
        self.assertEqual(on_disk, events)
        self.assertEqual(log.tail(500), events)

    def test_tail_since_and_memory_cap(self):
        log = DecisionLog(self.path)
        for i in range(600):
            log.write("sample", ts=float(i), cpu=0.1)
        self.assertEqual(len(log.tail(1000)), 500)
        self.assertEqual(log.tail(2)[-1]["ts"], 599.0)
        self.assertEqual([e["ts"] for e in log.since(597.0)], [598.0, 599.0])

    def test_rotation(self):
        log = DecisionLog(self.path, max_bytes=300)
        for i in range(20):
            log.write("error", where="t", message="x" * 40, ts=float(i))
        self.assertTrue(os.path.exists(self.path + ".1"))
        self.assertLessEqual(os.path.getsize(self.path), 300)

    def test_disk_error_does_not_raise(self):
        blocker = os.path.join(self.tmp.name, "file")
        with open(blocker, "w") as f:
            f.write("x")
        log = DecisionLog(os.path.join(blocker, "sub", "d.jsonl"))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            log.write("safe_mode", reason="a")
            log.write("safe_mode", reason="b")
        self.assertEqual(len(caught), 1)
        self.assertEqual([e["reason"] for e in log.tail(10)], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
