"""Static checks on deploy/ scripts (they run for real only on the Linux VM)."""
import glob
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = sorted(glob.glob(os.path.join(ROOT, "deploy", "*.sh")))


@unittest.skipUnless(shutil.which("bash"), "bash missing")
class TestDeploy(unittest.TestCase):
    def test_scripts_exist(self):
        names = {os.path.basename(s) for s in SCRIPTS}
        self.assertTrue({"pc_gateway_setup.sh", "reset.sh", "vm_gate.sh"} <= names)

    def test_bash_syntax(self):
        for s in SCRIPTS:
            r = subprocess.run(["bash", "-n", s], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{s}: {r.stderr}")

    def test_service_hardening(self):
        text = open(os.path.join(ROOT, "deploy", "laglens.service")).read()
        for opt in ("CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_RAW",
                    "AmbientCapabilities=CAP_NET_ADMIN CAP_NET_RAW", "NoNewPrivileges=yes",
                    "ProtectSystem=strict", "ProtectHome=yes",
                    "ReadWritePaths=/opt/laglens/results", "PrivateTmp=yes",
                    "ExecStopPost=", "--safe-mode", "Restart=on-failure"):
            self.assertIn(opt, text)


if __name__ == "__main__":
    unittest.main()
