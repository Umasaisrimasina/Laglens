"""Regression tests for real-home interface validation."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "lab" / "real_quick_orchestrator.sh"


class RealQuickOrchestratorInterfaces(unittest.TestCase):
    def run_dry(self, interfaces=(), **values):
        with tempfile.TemporaryDirectory() as tmp:
            fake_ip = Path(tmp) / "ip"
            cases = "|".join(interfaces)
            fake_ip.write_text(
                "#!/bin/sh\n"
                "[ \"$1 $2 $3\" = \"link show dev\" ] || exit 2\n"
                f"case \"$4\" in {cases}) exit 0;; *) exit 1;; esac\n"
            )
            fake_ip.chmod(0o755)
            env = os.environ.copy()
            env.pop("WAN_IF", None)
            env.pop("LAN_IF", None)
            env.update({key: str(value) for key, value in values.items()})
            env["PATH"] = f"{tmp}{os.pathsep}{env['PATH']}"
            return subprocess.run(
                ["bash", str(SCRIPT), "--dry-run"],
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )

    def test_requires_explicit_wan_interface(self):
        result = self.run_dry()
        self.assertEqual(result.returncode, 2)
        self.assertIn("WAN_IF is required", result.stderr)

    def test_requires_explicit_lan_interface(self):
        result = self.run_dry(("uplink0",), WAN_IF="uplink0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("LAN_IF is required", result.stderr)

    def test_rejects_an_interface_that_does_not_exist(self):
        result = self.run_dry(("uplink0",), WAN_IF="uplink0", LAN_IF="client0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("interface not found: client0", result.stderr)

    def test_validates_and_uses_both_selected_interfaces(self):
        result = self.run_dry(
            ("uplink0", "client0"),
            WAN_IF="uplink0",
            LAN_IF="client0",
            ARMS="none",
            N=1,
            IDLE=1,
            LOAD=1,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("read rx_bytes/tx_bytes of uplink0", result.stdout)
        self.assertIn("done:", result.stdout)


if __name__ == "__main__":
    unittest.main()
