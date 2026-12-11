"""lab/stability.py on a synthetic decisions.jsonl (no Linux needed)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lab"))
import stability  # noqa: E402


def ev(ts, type, **kw):
    return dict(ts=ts, type=type, **kw)


def rate(ts, old, new, d="down"):
    return ev(ts, "rate", wan="wan1", dir=d, old_kbit=old, new_kbit=new)


BASE = [
    ev(0, "action", id="a1", kind="rate_cut", params={"wan": "wan1", "dir": "down", "kbit": 17000}),
    rate(1, 20000, 17000),
    ev(10, "verify", action_id="a1", outcome="keep"),
]


class StabilityTest(unittest.TestCase):
    def test_stable_run(self):
        r = stability.stability(BASE + [rate(40, 17000, 15000)], 20000, end_ts=100)
        self.assertTrue(r["keep_found"])
        self.assertEqual((r["upward_events"], r["seconds_above_margin"], r["max_rate_kbit"]),
                         (0, 0.0, 17000))

    def test_climb_is_measured(self):
        up = [rate(20, 17000, 22000), rate(21, 22000, 26000), rate(30, 26000, 19000)]
        r = stability.stability(BASE + up, 20000, end_ts=100, load_end_ts=20.5)
        self.assertEqual(r["upward_events"], 2)
        self.assertEqual(r["upward_events_after_load_end"], 1)
        self.assertEqual(r["max_rate_kbit"], 26000)
        self.assertEqual(r["seconds_above_margin"], 9.0)   # 26000 > 23000 from t=21 to t=30
        self.assertEqual(r["excursions_above_margin"], 1)

    def test_no_keep_and_other_direction_ignored(self):
        r = stability.stability([rate(1, 1, 2)], 20000)
        self.assertFalse(r["keep_found"])
        r = stability.stability(BASE, 20000, direction="up")
        self.assertFalse(r["keep_found"])

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "decisions.jsonl"
            p.write_text("\n".join(json.dumps(e) for e in BASE) + "\nnot json\n")
            out = Path(t) / "stability.json"
            r = subprocess.run([sys.executable, str(ROOT / "lab" / "stability.py"), str(p),
                                "--isp-kbit", "20000", "--out", str(out)],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(out.read_text())["label"], "EMULATED, SMOKE ONLY")


if __name__ == "__main__":
    unittest.main()
