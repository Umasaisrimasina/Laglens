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


def port_only_rows(sessions_per_class=6, n=15, seed=0):
    """Synthetic: the label is fully determined by remote_port; every other feature is noise
    drawn from the same distribution for all classes. Code tests only, never a result."""
    rng = random.Random(seed)
    ports = {"voice": 3478, "game": 27015, "video": 443, "bulk": 5201, "best_effort": 8080}
    rows = []
    for c in CLASSES:
        for s in range(sessions_per_class):
            for t in range(n):
                rows.append({"session_id": f"{c}-{s}", "ts": float(t), "label": c,
                             "label_source": "generator", "proto_udp": float(rng.random() < 0.5),
                             "family": 4.0, "remote_port": float(ports[c]), "rport_rtc": 0,
                             "rport_443": 0, "kbps_up": rng.uniform(1, 1000),
                             "kbps_down": rng.uniform(1, 1000), "pps_up": rng.uniform(1, 500),
                             "pps_down": rng.uniform(1, 500), "size_up": rng.uniform(50, 1400),
                             "size_down": rng.uniform(50, 1400),
                             "duration_s": rng.uniform(1, 60), "busy_frac": rng.random()})
    return rows


class FeatureListTest(unittest.TestCase):
    def test_port_features_are_in_feature_names(self):
        from laglens.brain.classifier import FEATURE_NAMES
        self.assertEqual(set(FEATURE_NAMES) & ev.PORT_FEATURES, {"remote_port"})

    def test_row_vector_drops_named_features(self):
        r = synthetic_rows(sessions_per_class=1, n=1)[0]
        full, reduced = ev.row_vector(r), ev.row_vector(r, {"remote_port"})
        self.assertEqual(len(reduced), len(full) - 1)
        self.assertNotIn(r["remote_port"], reduced)


@unittest.skipUnless(HAVE_ML, "lightgbm/scikit-learn/numpy not installed")
class AblationTest(unittest.TestCase):
    def _train(self, rows, d, drop=None):
        return tr.train(rows, tr.split_sessions(rows), d, drop_features=drop)

    def test_dropped_feature_shortens_recorded_list_and_predicts(self):
        from laglens.brain.classifier import FEATURE_NAMES, MLClassifier
        rows = synthetic_rows()
        with tempfile.TemporaryDirectory() as d:
            info = self._train(rows, d, {"remote_port"})
            self.assertEqual(len(info["features"]), len(FEATURE_NAMES) - 1)
            self.assertNotIn("remote_port", info["features"])
            self.assertEqual(info["dropped_features"], ["remote_port"])
            ml = MLClassifier(info["model_file"], info["threshold"])
            self.assertFalse(ml.using_rules)
            self.assertEqual(ml.feature_names, info["features"])
            cls, conf, _ = ml.predict(ev.row_to_flow(rows[0]))
            self.assertIn(cls, CLASSES)
            self.assertEqual(ml.note, "")

    def test_old_model_without_feature_list_still_loads(self):
        import json
        from laglens.brain.classifier import FEATURE_NAMES, MLClassifier
        rows = synthetic_rows()
        with tempfile.TemporaryDirectory() as d:
            info = self._train(rows, d)
            meta = os.path.join(d, "flow_lgbm.json")
            old = json.load(open(meta))
            del old["features"]
            json.dump(old, open(meta, "w"))
            ml = MLClassifier(info["model_file"], info["threshold"])
            self.assertFalse(ml.using_rules)
            self.assertEqual(ml.feature_names, FEATURE_NAMES)
            self.assertIn(ml.predict(ev.row_to_flow(rows[0]))[0], CLASSES)
            os.remove(meta)  # no json at all (the shipped txt-only case)
            self.assertEqual(MLClassifier(info["model_file"]).feature_names, FEATURE_NAMES)

    def test_label_set_by_port_is_learned_with_ports_and_lost_without(self):
        rows = port_only_rows()
        on = ev.loso_eval(rows)
        off = ev.loso_eval(rows, drop_features={"remote_port"})
        self.assertEqual(off["dropped_features"], ["remote_port"])
        self.assertGreater(on["ml"]["macro_f1"]["mean"], 0.95)
        self.assertLess(off["ml"]["macro_f1"]["mean"], 0.4)  # chance for 5 classes is about 0.2
        text = "\n".join(ev._ablation_section(on, off))
        self.assertIn("`remote_port`", text)
        self.assertIn("rules baseline is identical", text)


class LosoFoldsTest(unittest.TestCase):
    def test_every_session_held_out_once_one_per_class(self):
        rows = synthetic_rows(sessions_per_class=4, n=3)
        folds = ev.loso_folds(rows)
        self.assertEqual(len(folds), 4)
        flat = [s for f in folds for s in f]
        self.assertEqual(sorted(flat), sorted({r["session_id"] for r in rows}))
        for f in folds:
            self.assertEqual(sorted(s.rsplit("-", 1)[0] for s in f), sorted(CLASSES))

    def test_too_few_sessions(self):
        with self.assertRaises(ValueError):
            ev.loso_folds(synthetic_rows(sessions_per_class=2, n=3))

    def test_report_section_labelled_emulated(self):
        rows = synthetic_rows(sessions_per_class=3, n=5)
        rules = ev.eval_rules(rows)
        spread = {"mean": 0.5, "min": 0.4, "max": 0.6}
        side = {"macro_f1": spread, "abstain_rate": spread, "per_class": {c: spread for c in CLASSES}}
        loso = {"n_sessions": 15, "n_folds": 3, "seeds": [1], "n_runs": 3, "ml": side, "rules": side}
        meta = ev.build_meta(rows, {"test_sessions": ["voice-0"], "threshold": 0.7}, "x.csv", True)
        text = ev.render_report(meta, rules, rules, loso)
        self.assertIn("EMULATED", text)
        self.assertIn("0.500 (0.400 to 0.600)", text)
        self.assertNotIn("one-way", text)


@unittest.skipUnless(HAVE_ML, "lightgbm/scikit-learn/numpy not installed")
class LosoEvalTest(unittest.TestCase):
    def test_real_retraining_per_fold_and_seed(self):
        rows = synthetic_rows(sessions_per_class=4, n=10)
        res = ev.loso_eval(rows, seeds=[1, 2])
        self.assertEqual((res["n_folds"], res["n_runs"]), (4, 8))
        for run in res["runs"]:
            held = set(run["held_out"])
            self.assertEqual(len(held), len(CLASSES))
        self.assertLessEqual(res["ml"]["macro_f1"]["min"], res["ml"]["macro_f1"]["max"])
        self.assertTrue(0.0 <= res["rules"]["macro_f1"]["mean"] <= 1.0)
        self.assertEqual(set(res["ml"]["per_class"]), set(CLASSES))

    def test_loso_section_formatting(self):
        # Regression test: ensure _loso_section doesn't crash on format strings
        spread = {"mean": 0.5, "min": 0.4, "max": 0.6}
        side = {"macro_f1": spread, "abstain_rate": spread, "per_class": {c: spread for c in CLASSES}}
        m = {"n_sessions": 15, "n_folds": 3, "seeds": [1, 2], "n_runs": 6, "ml": side, "rules": side,
             "runs": [{"fold": 0, "seed": 1, "held_out": ["voice-0", "game-0", "video-0"],
                       "ml": {"macro_f1": 0.8, "per_class": {c: 0.5 for c in CLASSES}, "abstain_rate": 0.1},
                       "rules": {"macro_f1": 0.6, "per_class": {c: 0.4 for c in CLASSES}, "abstain_rate": 0.2}}]}
        text = "\n".join(ev._loso_section(m))
        self.assertIn("0.500 (0.400 to 0.600)", text)
        self.assertIn("fold", text)
        self.assertIn("10.0%", text)  # abstain_rate formatting
        self.assertIn("20.0%", text)

    def test_loso_with_dropped_features_retrains_without_them(self):
        rows = synthetic_rows(sessions_per_class=4, n=10)
        res = ev.loso_eval(rows, seeds=[1], drop_features=ev.PORT_FEATURES)
        in_model = ev.PORT_FEATURES & set(ev.FEATURE_NAMES)  # rport_* are CSV columns only
        self.assertEqual(set(res["dropped_features"]), in_model)
        self.assertEqual(len(res["features_used"]), len(ev.FEATURE_NAMES) - len(in_model))
        for pf in in_model:
            self.assertNotIn(pf, res["features_used"])

    def test_ablation_section_rendering(self):
        spread = {"mean": 0.5, "min": 0.4, "max": 0.6}
        side = {"macro_f1": spread, "abstain_rate": spread, "per_class": {c: spread for c in CLASSES}}
        full = {"n_sessions": 15, "n_folds": 3, "seeds": [1], "n_runs": 3, "ml": side, "rules": side,
                "features_used": list(ev.FEATURE_NAMES),
                "runs": [{"fold": i, "seed": 1, "held_out": ["v", "g", "vi", "b", "be"][:i+1],
                          "ml": {"macro_f1": 0.8, "per_class": {c: 0.5 for c in CLASSES}, "abstain_rate": 0.1},
                          "rules": {"macro_f1": 0.6, "per_class": {c: 0.4 for c in CLASSES}, "abstain_rate": 0.2}}
                         for i in range(3)]}
        abl = {"n_sessions": 15, "n_folds": 3, "seeds": [1], "n_runs": 3, "ml": side, "rules": side,
               "dropped_features": list(ev.PORT_FEATURES),
               "features_used": [f for f in ev.FEATURE_NAMES if f not in ev.PORT_FEATURES],
               "runs": full["runs"]}
        text = "\n".join(ev._ablation_section(full, abl, list(ev.PORT_FEATURES)))
        self.assertIn("Feature ablation", text)
        self.assertIn("dropped", text.lower())
        self.assertIn("remote_port", text)


if __name__ == "__main__":
    unittest.main()
