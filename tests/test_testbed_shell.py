"""Shell-level regression tests for lab/testbed.sh router_mode (stubbed tools, no root, no Linux)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTBED = ROOT / "lab" / "testbed.sh"

STUB = """#!/usr/bin/env bash
echo "$(basename "$0") $*" >> "$STUB_LOG"
if [[ -n ${STUB_FAIL:-} && "$(basename "$0") $*" == *"$STUB_FAIL"* ]]; then exit 7; fi
exit 0
"""


class RouterModeShellTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        for name in ("tc", "ip", "modprobe", "nft", "conntrack", "jq", "iperf3", "sleep"):
            f = self.bin / name
            f.write_text(STUB)
            f.chmod(0o755)
        self.log = t / "stub.log"
        self.log.write_text("")
        self.run_dir = t / "run"
        self.run_dir.mkdir()

    def call(self, mode, fail="", env_extra=None):
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "STUB_LOG": str(self.log),
            "STUB_FAIL": fail,
            "HOME": self.tmp.name,
        }
        env.update(env_extra or {})
        script = f'source "{TESTBED}"; router_mode {mode} "{self.run_dir}"; echo AFTER_OK'
        return subprocess.run(["bash", "-c", script], env=env, capture_output=True,
                              text=True, timeout=20)

    def log_lines(self):
        return self.log.read_text().splitlines()

    def test_none_returns_zero(self):
        r = self.call("none")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AFTER_OK", r.stdout)
        self.assertFalse(any("cake" in ln for ln in self.log_lines()))

    def test_cake_returns_zero_regression(self):
        # Old code: `[[ $mode == autorate ]] && start_autorate; return` leaked status 1 under set -e.
        r = self.call("cake")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AFTER_OK", r.stdout)
        self.assertEqual(sum("qdisc add" in ln and "cake" in ln for ln in self.log_lines()), 2)

    def test_laglens_returns_zero(self):
        r = self.call("laglens")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AFTER_OK", r.stdout)
        self.assertTrue((self.run_dir / "daemon.pid").exists())
        subprocess.run(["bash", "-c", f'source "{TESTBED}"; disarm "{self.run_dir}"'],
                       env={"PATH": f"{self.bin}:{os.environ['PATH']}"}, timeout=20)

    def test_autorate_without_dir_exits_3(self):
        r = self.call("autorate", env_extra={"CAKE_AUTORATE_DIR": "", "CAKE_AUTORATE_CONFIG": ""})
        self.assertEqual(r.returncode, 3)
        self.assertIn("arm autorate skipped", r.stderr)
        self.assertNotIn("AFTER_OK", r.stdout)
        self.assertTrue(any("link del ifb-wan" in ln for ln in self.log_lines()[-4:]))

    def test_autorate_with_stub_dir_returns_zero(self):
        d = Path(self.tmp.name) / "ca"
        d.mkdir()
        (d / "cake-autorate.sh").write_text("#!/usr/bin/env bash\nexit 0\n")
        cfg = d / "cfg.sh"
        cfg.write_text("")
        r = self.call("autorate", env_extra={"CAKE_AUTORATE_DIR": str(d),
                                             "CAKE_AUTORATE_CONFIG": str(cfg)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AFTER_OK", r.stdout)
        self.assertTrue((self.run_dir / "autorate_commit.txt").exists())

    def test_failing_tc_propagates_and_cleans_up(self):
        r = self.call("cake", fail="filter add")
        self.assertEqual(r.returncode, 7)
        self.assertNotIn("AFTER_OK", r.stdout)
        lines = self.log_lines()
        add = max(i for i, ln in enumerate(lines) if "filter add" in ln)
        after = lines[add + 1:]
        self.assertTrue(any("qdisc del dev r1 root" in ln for ln in after), after)
        self.assertTrue(any("link del ifb-wan" in ln for ln in after), after)

    def test_failing_ifb_add_propagates(self):
        r = self.call("cake", fail="link add ifb-wan")
        self.assertEqual(r.returncode, 7)
        self.assertFalse(any("cake" in ln for ln in self.log_lines()))

    def test_unknown_mode_fails(self):
        r = self.call("bogus")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unknown mode", r.stderr)


if __name__ == "__main__":
    unittest.main()
