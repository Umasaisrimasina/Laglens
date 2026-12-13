"""Syntax and dry-run checks for lab/real_quick_orchestrator.sh (no root, no changes made)."""
import subprocess
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "lab" / "real_quick_orchestrator.sh"


class RealQuickShell(unittest.TestCase):
    def test_syntax(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(SCRIPT)]).returncode, 0)

    def test_dry_run(self):
        r = subprocess.run(["bash", str(SCRIPT), "--dry-run"], capture_output=True, text=True,
                           timeout=60, env={"PATH": "/usr/bin:/bin", "OUT_ROOT": "/tmp/rq_dry"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("RUN 2 · laglens · PRESS ENTER ON LAPTOP NOW", r.stdout)
        self.assertIn("python3 -m laglens --config", r.stdout)

    def test_rejects_bad_iface(self):
        r = subprocess.run(["bash", str(SCRIPT), "--dry-run"], capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "WAN_IF": "ifb-way-too-long-name"})
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
