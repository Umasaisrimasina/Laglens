"""Syntax and dry-run checks for lab/real_quick_orchestrator.sh (no root, no changes made)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "lab" / "real_quick_orchestrator.sh"


class RealQuickShell(unittest.TestCase):
    def test_syntax(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(SCRIPT)]).returncode, 0)

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_ip = Path(tmp) / "ip"
            fake_ip.write_text(
                '#!/bin/sh\ncase "$4" in uplink0|client0) exit 0;; *) exit 1;; esac\n'
            )
            fake_ip.chmod(0o755)
            env = {
                "PATH": f"{tmp}{os.pathsep}/usr/bin:/bin",
                "OUT_ROOT": "/tmp/rq_dry",
                "WAN_IF": "uplink0",
                "LAN_IF": "client0",
            }
            r = subprocess.run(["bash", str(SCRIPT), "--dry-run"], capture_output=True,
                               text=True, timeout=60, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("RUN 2 · laglens · PRESS ENTER ON LAPTOP NOW", r.stdout)
        self.assertIn("python3 -m laglens --config", r.stdout)

    def test_rejects_bad_iface(self):
        r = subprocess.run(["bash", str(SCRIPT), "--dry-run"], capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "WAN_IF": "ifb-way-too-long-name"})
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
