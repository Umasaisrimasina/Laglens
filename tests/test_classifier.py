import unittest

from laglens.brain.classifier import FEATURE_NAMES, RuleClassifier, features
from laglens.core.contracts import Flow


def flow(proto="tcp", rport=443, **kw):
    return Flow(key=f"{proto}|10.0.1.2|40000|203.0.113.5|{rport}", proto=proto, family=4,
                lan_ip="10.0.1.2", lan_port=40000, remote_ip="203.0.113.5",
                remote_port=rport, **kw)


class RuleClassifierTest(unittest.TestCase):
    def setUp(self):
        self.rc = RuleClassifier(abstain_below=0.6)

    def test_voice_from_meet_port(self):
        # synthetic_conntrack.txt flow 1: udp to 19305, ~200 pps both ways
        f = flow("udp", 19305, kbps_up=100, kbps_down=500, pps_up=100, pps_down=100,
                 size_up=200, size_down=1000)
        self.assertEqual(self.rc.predict(f), ("voice", 0.9, False))

    def test_game_small_udp_packets(self):
        f = flow("udp", 3074, kbps_up=60, kbps_down=80, pps_up=60, pps_down=60,
                 size_up=100, size_down=130)
        cls, conf, abst = self.rc.predict(f)
        self.assertEqual((cls, conf, abst), ("game", 0.6, False))

    def test_video_on_443(self):
        f = flow("tcp", 443, kbps_down=6000, kbps_up=200, busy_frac=0.4, duration_s=60)
        self.assertEqual(self.rc.predict(f)[0], "video")

    def test_bulk_sustained_download(self):
        f = flow("tcp", 443, kbps_down=40000, busy_frac=0.95, duration_s=120)
        self.assertEqual(self.rc.predict(f)[0], "bulk")

    def test_abstains_on_unknown(self):
        cls, conf, abst = self.rc.predict(flow("tcp", 8080, kbps_down=50))
        self.assertEqual((cls, conf, abst), ("best_effort", 0.5, True))

    def test_features_order_and_no_payload(self):
        feats = features(flow("udp", 19305, kbps_up=1))
        self.assertEqual(list(feats), FEATURE_NAMES)
        self.assertEqual(feats["is_udp"], 1.0)


class RecordedFeaturesTest(unittest.TestCase):
    """MLClassifier builds vectors from the model's own feature list (no lightgbm needed)."""

    class Spy:
        classes = ["voice", "game", "video", "bulk", "best_effort"]

        def __init__(self):
            self.seen = None

        def predict_proba(self, rows):
            self.seen = rows[0]
            return [[0.9, 0.025, 0.025, 0.025, 0.025]]

    def _flow(self):
        return Flow(key="udp|10.0.1.2|1|1.2.3.4|3478", proto="udp", family=4, lan_ip="10.0.1.2",
                    lan_port=1, remote_ip="1.2.3.4", remote_port=3478, kbps_up=7.0)

    def test_reduced_list_gives_shorter_vector(self):
        from laglens.brain.classifier import MLClassifier
        names = [n for n in FEATURE_NAMES if n != "remote_port"]
        spy = self.Spy()
        MLClassifier(model=spy, feature_names=names).predict(self._flow())
        self.assertEqual(len(spy.seen), len(FEATURE_NAMES) - 1)
        self.assertNotIn(3478.0, spy.seen)

    def test_default_is_full_list_and_unknown_name_falls_back(self):
        from laglens.brain.classifier import MLClassifier
        spy = self.Spy()
        MLClassifier(model=spy).predict(self._flow())
        self.assertEqual(len(spy.seen), len(FEATURE_NAMES))
        self.assertTrue(MLClassifier(model=self.Spy(), feature_names=["nope"]).using_rules)


if __name__ == "__main__":
    unittest.main()


class FakeModel:
    classes = ["voice", "game", "video", "bulk", "best_effort"]

    def __init__(self, probs):
        self.probs = probs

    def predict_proba(self, rows):
        return [self.probs for _ in rows]


class MLFacadeTest(unittest.TestCase):
    def setUp(self):
        from laglens.core import config
        self.cfg = config.load("configs/lab.json")
        self.cfg.classifier.mode = "ml"

    @staticmethod
    def _flow(port=19305):
        return Flow(key=f"udp|10.0.1.2|1|1.2.3.4|{port}", proto="udp", family=4, lan_ip="10.0.1.2",
                    lan_port=1, remote_ip="1.2.3.4", remote_port=port)

    def test_missing_model_falls_back_to_rules(self):
        import os
        import tempfile
        from laglens.brain.classifier import Classifier
        with tempfile.TemporaryDirectory() as d:
            self.cfg.classifier.model_path = os.path.join(d, "absent.txt")
            c = Classifier(self.cfg)
        self.assertIn("using rules", c.note)
        f = self._flow()
        for _ in range(3):
            c.classify([f])
        self.assertEqual(f.cls, "voice")

    def test_unknown_until_three_samples_then_model_and_abstain(self):
        from laglens.brain.classifier import Classifier
        c = Classifier(self.cfg, model=FakeModel([0.1, 0.1, 0.1, 0.6, 0.1]))
        f = self._flow()
        c.classify([f]); c.classify([f])
        self.assertEqual((f.cls, f.abstained), ("UNKNOWN", True))
        c.classify([f])
        self.assertEqual((f.cls, f.abstained), ("bulk", False))
        c2 = Classifier(self.cfg, model=FakeModel([0.3, 0.2, 0.2, 0.2, 0.1]))
        g = self._flow()
        for _ in range(3):
            c2.classify([g])
        self.assertTrue(g.abstained)

    def test_correction_is_sticky_until_flow_ends(self):
        from laglens.brain.classifier import Classifier
        c = Classifier(self.cfg, model=FakeModel([0.9, 0.025, 0.025, 0.025, 0.025]))
        f = self._flow()
        c.classify([f])
        c.correct(f, "bulk")
        for _ in range(4):
            c.classify([f])
            self.assertEqual((f.cls, f.corrected), ("bulk", True))
        c.classify([self._flow(40000)])      # flow ended (others remain)
        g = self._flow()
        for _ in range(3):
            c.classify([g])
        self.assertEqual((g.cls, g.corrected), ("voice", False))
        c.correct("10.0.1.2", "video")       # host correction
        c.classify([g])
        self.assertEqual((g.cls, g.corrected), ("video", True))
        with self.assertRaises(ValueError):
            c.correct(g, "nope")


class EmptyReadKeepsCorrectionsTest(unittest.TestCase):
    def test_empty_flow_list_keeps_corrections(self):
        from laglens.brain.classifier import Classifier
        from laglens.core import config
        c = Classifier(config.load("configs/lab.json"))
        key = "tcp|10.0.1.2|1|203.0.113.5|443"
        c.correct(key, "voice")
        f = Flow(key=key, proto="tcp", family=4, lan_ip="10.0.1.2", lan_port=1,
                 remote_ip="203.0.113.5", remote_port=443)
        c.classify([])
        self.assertEqual(c.classify([f])[0].cls, "voice")
