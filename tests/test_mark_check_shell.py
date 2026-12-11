"""Shell-level tests for lab/mark_check.sh: syntax and input validation only (no root, no Linux).
The real run (nft sets, daemon, iperf3, dashboard POST) is VM-only and UNVERIFIED."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "lab" / "mark_check.sh"

STUB = """#!/usr/bin/env bash
if [[ $(basename "$0") == ip && "$*" == "netns list" ]]; then
  [[ -n ${STUB_UP:-} ]] && echo ll-rtr
fi
exit 0
"""


class MarkCheckShellTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin = Path(self.tmp.name) / "bin"
        self.bin.mkdir()
        for name in ("tc", "ip", "nft", "conntrack", "jq", "iperf3"):
            (self.bin / name).write_text(STUB)
            (self.bin / name).chmod(0o755)
        self.out = Path(self.tmp.name) / "out"

    def call(self, up=True, **env_extra):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": self.tmp.name,
               "OUT": str(self.out)}
        if up:
            env["STUB_UP"] = "1"
        env.update(env_extra)
        return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True,
                              timeout=60)

    def test_syntax_and_expected_nft_names(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(SCRIPT)]).returncode, 0)
        text = SCRIPT.read_text()
        self.assertIn("nft -n list set inet laglens bulk4", text)
        self.assertIn("nft -n list set inet laglens boost4", text)
        self.assertIn("/api/intent/boost", text)
        self.assertIn("new_run_dir markcheck-laglens", text)
        self.assertIn("new_run_dir fault-laglens", (ROOT / "lab" / "fault_inject.sh").read_text())

    def test_testbed_not_up_fails_without_run_dir(self):
        r = self.call(up=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not up", r.stderr)
        self.assertFalse(self.out.exists())

    def test_bad_settings_rejected_before_run_dir(self):
        for env, msg in (({"LOAD_S": "30"}, "LOAD_S must be at least 40"),
                         ({"LOAD_S": "abc"}, "whole numbers"),
                         ({"BOOST": "2"}, "BOOST must be 0 or 1"),
                         ({"BOOST_MIN": "0"}, "BOOST_MIN must be 1 to 60"),
                         ({"CLIENT_IP": "10.0.1.2;x"}, "CLIENT_IP")):
            r = self.call(**env)
            self.assertNotEqual(r.returncode, 0, env)
            self.assertIn(msg, r.stderr)
            self.assertFalse(self.out.exists(), env)


if __name__ == "__main__":
    unittest.main()
