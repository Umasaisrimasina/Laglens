import copy
import json
import os
import tempfile
import unittest

from laglens.core import config
from laglens.core.config import ConfigError
from laglens.core.contracts import Level

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lab():
    with open(os.path.join(ROOT, "configs", "lab.json")) as fh:
        return json.load(fh)


class TestConfig(unittest.TestCase):
    def test_lab_loads(self):
        cfg = config.load(os.path.join(ROOT, "configs", "lab.json"))
        self.assertEqual(cfg.lan_iface, "r0")
        self.assertEqual(cfg.wans[0].down_kbit, 100000)
        self.assertEqual(cfg.wans[0].shape_frac, 0.9)
        self.assertEqual(cfg.devices[0].name, "call-laptop")
        self.assertEqual(cfg.dashboard.host, "127.0.0.1")
        self.assertIsNone(cfg.level_override)

    def test_level_override(self):
        for value, want in [(None, None), ("FULL", Level.FULL), ("ADDON", Level.ADDON),
                            ("diagnose", Level.DIAGNOSE), (0, Level.FULL), (1, Level.PARTIAL),
                            (2, Level.ADDON), (3, Level.DIAGNOSE)]:
            d = _lab()
            d["level_override"] = value
            self.assertEqual(config.from_dict(d).level_override, want, value)
        for bad in ("BOGUS", 4, -1, True, 1.5):
            d = _lab()
            d["level_override"] = bad
            with self.assertRaises(ConfigError) as cm:
                config.from_dict(d)
            self.assertIn("level_override", str(cm.exception))

    def test_home_loads(self):
        cfg = config.load(os.path.join(ROOT, "configs", "home_pc.json"))
        self.assertEqual(len(cfg.devices), 3)
        self.assertTrue(cfg.wans[0].masquerade)
        self.assertEqual(cfg.dashboard.host, "127.0.0.1")

    def test_missing_key_named(self):
        d = _lab()
        del d["wans"][0]["iface"]
        with self.assertRaises(ConfigError) as cm:
            config.from_dict(d)
        self.assertIn("missing key: wans[0].iface", str(cm.exception))
        d = _lab()
        del d["lan_iface"]
        with self.assertRaisesRegex(ConfigError, "missing key: lan_iface"):
            config.from_dict(d)

    def test_wrong_type_and_defaults(self):
        d = _lab()
        d["wans"][0]["down_kbit"] = "fast"
        with self.assertRaisesRegex(ConfigError, "wans\\[0\\].down_kbit"):
            config.from_dict(d)
        d = _lab()
        del d["dashboard"]
        del d["wifi"]
        cfg = config.from_dict(d)
        self.assertEqual(cfg.dashboard.host, "127.0.0.1")
        self.assertEqual(cfg.wifi.hog_weight, 64)

    def test_policy_settle_s(self):
        d = _lab()
        self.assertEqual(config.from_dict(d).estimator.policy_settle_s, 5.0)
        d["estimator"]["policy_settle_s"] = 0
        self.assertEqual(config.from_dict(d).estimator.policy_settle_s, 0.0)
        d["estimator"]["policy_settle_s"] = -1
        with self.assertRaisesRegex(ConfigError, "policy_settle_s"):
            config.from_dict(d)

    def test_comment_ignored_unknown_warns(self):
        d = _lab()
        d["_note"] = "x"
        d["wans"][0]["_comment"] = "y"
        with self.assertNoLogs("laglens.config", level="WARNING"):
            config.from_dict(d)
        d["surprise"] = 1
        with self.assertLogs("laglens.config", level="WARNING") as cm:
            config.from_dict(d)
        self.assertIn("surprise", cm.output[0])

    def test_broken_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "bad.json")
            with open(p, "w") as fh:
                fh.write("{not json")
            with self.assertRaisesRegex(ConfigError, "invalid JSON"):
                config.load(p)
        with self.assertRaisesRegex(ConfigError, "not found"):
            config.load("/nonexistent/x.json")


if __name__ == "__main__":
    unittest.main()
