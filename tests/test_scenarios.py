"""Every scenarios/*.json passes the runner schema and has the shape docs/04 asks for."""
import glob
import json
import os
import shutil
import subprocess
import unittest

from scenarios import runner

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "scenarios", "*.json")))


class TestScenarioFiles(unittest.TestCase):
    def test_expected_files(self):
        names = {os.path.basename(f) for f in FILES}
        self.assertTrue({"S1.json", "S2.json", "S3.json", "S4.json", "S5.json", "F.json"} <= names)

    def test_all_validate(self):
        for f in FILES:
            sc = runner.load_scenario(f)
            self.assertEqual(sc["name"] + ".json", os.path.basename(f))

    def test_s2_step_times(self):
        sc = runner.load_scenario(os.path.join(ROOT, "scenarios", "S2.json"))
        inj = [s for s in sc["steps"] if s["op"] == "inject"]
        self.assertEqual([(s["at_s"], s["rate"]) for s in inj], [(10, "20mbit"), (40, "100mbit")])

    def test_injects_have_truth_where_a_verdict_is_expected(self):
        sc = runner.load_scenario(os.path.join(ROOT, "scenarios", "F.json"))
        truths = [s.get("truth") for s in sc["steps"] if s["op"] == "inject"]
        self.assertIn("LINE_DOWN", truths)
        self.assertIn("ISP_PATH", truths)

    def test_s4_is_real_home_only(self):
        sc = runner.load_scenario(os.path.join(ROOT, "scenarios", "S4.json"))
        self.assertEqual(sc["envs"], ["home"])

    def test_lab_scenarios_run_on_fake_executor(self):
        import tempfile
        from pathlib import Path
        for name in ("S1", "S2", "F"):
            sc = runner.load_scenario(os.path.join(ROOT, "scenarios", f"{name}.json"))
            with tempfile.TemporaryDirectory() as d:
                clock = [0.0]
                r = runner.run(sc, "lab", "none", 1, Path(d) / "o", 1, runner.Executor(),
                               clock=lambda: clock[0],
                               sleep=lambda s: clock.__setitem__(0, clock[0] + max(s, 0.05)))
                self.assertEqual(r["status"], "ok", name)
                self.assertEqual(json.loads(json.dumps(r["label"])), "EMULATED")


@unittest.skipUnless(shutil.which("bash"), "bash missing")
class TestLabScripts(unittest.TestCase):
    def _run(self, *argv):
        return subprocess.run(["bash", os.path.join(ROOT, "lab", *argv[0]), *argv[1:]],
                              capture_output=True, text=True)

    def test_syntax(self):
        for s in ("run_matrix.sh", "demo.sh"):
            r = subprocess.run(["bash", "-n", os.path.join(ROOT, "lab", s)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_matrix_dry_run_is_interleaved(self):
        r = self._run(("run_matrix.sh",), "--dry-run", "--scenarios", "S1", "--arms",
                      "none,static,laglens", "--runs", "2", "--date", "20260101")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [l for l in r.stdout.splitlines() if l.startswith("[")]
        order = [(l.split()[1], l.split()[2]) for l in lines]
        self.assertEqual(order, [("S1", "none"), ("S1", "static"), ("S1", "laglens")] * 2)
        self.assertIn("results/20260101/emulated/S1/none/run1", lines[0])

    def test_matrix_rejects_bad_input(self):
        self.assertEqual(self._run(("run_matrix.sh",), "--dry-run", "--arms", "bogus").returncode, 2)
        self.assertEqual(self._run(("run_matrix.sh",), "--dry-run", "--scenarios", "../x").returncode, 2)

    def test_demo_dry_run(self):
        r = self._run(("demo.sh",), "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("EMULATED", r.stdout)


if __name__ == "__main__":
    unittest.main()
