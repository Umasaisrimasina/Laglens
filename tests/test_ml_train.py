import importlib.util
import os
import random
import tempfile
import unittest

from laglens.brain.classifier import CLASSES
from ml import evaluate as ev
from ml import train_classifier as tr

HAVE_ML = all(importlib.util.find_spec(m) for m in ("numpy", "lightgbm", "sklearn"))


def synthetic_rows(sessions_per_class=6, n=20, seed=0):
    """Synthetic data for code tests only. Never a result."""
    rng = random.Random(seed)
    prof = {  # proto_udp, port, kbps_up, kbps_down, pps, size, busy
        "voice": (1, 3478, 64, 64, 50, 160, 0.0), "game": (1, 27015, 40, 50, 60, 100, 0.0),
        "video": (0, 443, 100, 6000, 500, 1200, 0.4), "bulk": (0, 5201, 50, 40000, 3000, 1400, 1.0),
        "best_effort": (0, 8080, 20, 200, 30, 600, 0.1)}
    rows = []
    for c in CLASSES:
        u, port, ku, kd, pps, size, busy = prof[c]
        for s in range(sessions_per_class):
            for t in range(n):
                j = lambda v: v * rng.uniform(0.8, 1.2)
                rows.append({"session_id": f"{c}-{s}", "ts": float(t), "label": c,
                             "label_source": "generator", "proto_udp": float(u), "family": 4.0,
                             "remote_port": float(port), "rport_rtc": 0, "rport_443": 0,
                             "kbps_up": j(ku), "kbps_down": j(kd), "pps_up": j(pps),
                             "pps_down": j(pps), "size_up": j(size), "size_down": j(size),
                             "duration_s": float(t + 1), "busy_frac": busy})
    return rows


class SplitTest(unittest.TestCase):
    def test_no_session_in_two_parts_and_every_class_in_each(self):
        rows = synthetic_rows()
        sp = tr.split_sessions(rows)
        parts = [set(sp[k]) for k in ("train", "val", "test")]
        self.assertEqual(len(set.union(*parts)), len(set(r["session_id"] for r in rows)))
        self.assertFalse(parts[0] & parts[1] or parts[0] & parts[2] or parts[1] & parts[2])
        for part in parts:
            self.assertEqual({s.rsplit("-", 1)[0] for s in part}, set(CLASSES))

    def test_too_few_sessions(self):
        with self.assertRaises(ValueError):
            tr.split_sessions(synthetic_rows(sessions_per_class=2))

    def test_deterministic(self):
        rows = synthetic_rows()
        self.assertEqual(tr.split_sessions(rows, 3), tr.split_sessions(rows, 3))


class ThresholdTest(unittest.TestCase):
    def test_lowest_threshold_meeting_precision(self):
        confs = [0.99, 0.95, 0.9, 0.8, 0.7, 0.6]
        ok = [True, True, True, True, False, False]
        self.assertEqual(tr.choose_threshold(confs, ok), (0.8, True))

    def test_unreachable_target_flagged(self):
        self.assertEqual(tr.choose_threshold([0.9, 0.8], [False, False]),
                         (tr.DEFAULT_THRESHOLD, False))

    def test_ties_evaluated_together(self):
        # at conf 0.5 both rows tie: precision 2/3 < 0.95 so the answer stays at 0.9
        self.assertEqual(tr.choose_threshold([0.9, 0.5, 0.5], [True, True, False]), (0.9, True))


class MetricsTest(unittest.TestCase):
    def test_f1_and_confusion(self):
        y = ["voice", "voice", "game", "bulk"]
        p = ["voice", "game", "game", "bulk"]
        s = ev.f1_scores(y, p)
        self.assertAlmostEqual(s["per_class"]["voice"], 2 / 3)
        self.assertAlmostEqual(s["per_class"]["game"], 2 / 3)
        self.assertEqual(s["per_class"]["bulk"], 1.0)
        self.assertEqual(s["per_class"]["video"], 0.0)
        self.assertAlmostEqual(s["macro_f1"], (2 / 3 + 2 / 3 + 1) / 5)
        self.assertEqual(ev.confusion(y, p)["voice"]["game"], 1)

    def test_summarize_abstain(self):
        r = ev.summarize(["voice", "game"], [("voice", 0.9, False), ("voice", 0.3, True)], 0.1)
        self.assertEqual((r["abstain_rate"], r["n_answered"]), (0.5, 1))

    def test_rules_on_synthetic_and_report_text(self):
        rows = synthetic_rows(sessions_per_class=3, n=5)
        rules = ev.eval_rules(rows)
        self.assertEqual(rules["n"], len(rows))
        meta = ev.build_meta(rows, {"test_sessions": ["voice-0"], "threshold": 0.7}, "x.csv")
        text = ev.render_report(meta, rules, rules)
        self.assertIn("rules (baseline)", text)
        self.assertIn("NOT ahead", ev.render_report(
            meta, rules, dict(rules, all={"macro_f1": -1.0, "per_class": rules["all"]["per_class"]})))


@unittest.skipUnless(HAVE_ML, "lightgbm/scikit-learn/numpy not installed")
class TrainEvalTest(unittest.TestCase):
    def test_train_then_evaluate(self):
        import csv
        import json
        from ml.record_flows import COLUMNS
        rows = synthetic_rows()
        with tempfile.TemporaryDirectory() as d:
            data = os.path.join(d, "flows.csv")
            with open(data, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=COLUMNS)
                w.writeheader()
                w.writerows({c: r[c] for c in COLUMNS} for r in rows)
            models = os.path.join(d, "models")
            self.assertEqual(tr.main(["--data", data, "--out", models]), 0)
            info = json.load(open(os.path.join(models, "flow_lgbm.json")))
            self.assertEqual(info["labels"], CLASSES)
            report = os.path.join(d, "out", "report.md")
            self.assertEqual(ev.main(["--data", data, "--model",
                                      os.path.join(models, "flow_lgbm.json"), "--out", report]), 0)
            self.assertIn("LightGBM", open(report).read())


if __name__ == "__main__":
    unittest.main()
