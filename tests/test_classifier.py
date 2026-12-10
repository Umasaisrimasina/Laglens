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


if __name__ == "__main__":
    unittest.main()
