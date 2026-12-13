import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis import summarize_real_quick as s  # noqa: E402


def ping_lines(rtts, t0=100.0, seq0=1):
    return "".join(f"[{t0 + i * 0.1:.6f}] 64 bytes from 1.1.1.1: icmp_seq={seq0 + i} ttl=57 time={r} ms\n"
                   for i, r in enumerate(rtts))


class RealQuickTest(unittest.TestCase):
    def test_summary_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "real_home_quick"
            run = root / "S1" / "baseline" / "run1"
            run.mkdir(parents=True)
            (run / "idle_rtt.txt").write_text(ping_lines([10, 12, 11]))
            (run / "load_rtt.txt").write_text(
                ping_lines([20, 30, 40, 50, 60]) +
                "\n--- 1.1.1.1 ping statistics ---\n10 packets transmitted, 9 received, 10% packet loss\n")
            (run / "manifest.txt").write_text(
                "load_s=10\nwan_rx_bytes_start=1000\nwan_rx_bytes_end=5001000\n")
            self.assertEqual(s.main([str(root)]), 0)
            summ = json.loads((root / "summary.json").read_text())
            r = summ["arms"]["baseline"]["runs"][0]
            self.assertEqual(r["idle_median_ms"], 11)
            self.assertEqual(r["load_p50_ms"], 40)
            self.assertAlmostEqual(r["added_p95_ms"], 58 - 11)
            self.assertAlmostEqual(r["loss_pct"], 10.0)
            self.assertAlmostEqual(r["goodput_mbps"], 4.0)
            rep = (root / "REPORT.md").read_text()
            self.assertIn("REAL HOME quick test (manual procedure, no automated gate;", rep)
            self.assertIn("N=1; 13 Dec 2026)", rep)
            self.assertNotIn("EMULATED", rep)

    def test_missing_inputs_are_na_and_no_arms_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertNotEqual(s.main([str(root)]), 0)
            (root / "S1" / "laglens" / "run1").mkdir(parents=True)
            self.assertEqual(s.main([str(root)]), 0)
            r = json.loads((root / "summary.json").read_text())["arms"]["laglens"]["runs"][0]
            self.assertIsNone(r["goodput_mbps"])
            self.assertIsNone(r["loss_pct"])
            self.assertIn("n/a", (root / "REPORT.md").read_text())

    def test_loss_from_seq_gaps(self):
        text = ping_lines([1, 1], seq0=1) + ping_lines([1, 1], t0=101, seq0=5)
        _, seqs, foot = s.parse_ping(text)
        self.assertIsNone(foot)
        self.assertAlmostEqual(s.loss_pct(None, seqs, None), 100.0 * 2 / 6)


if __name__ == "__main__":
    unittest.main()
