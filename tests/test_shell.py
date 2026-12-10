import os
import sys
import tempfile
import unittest
from unittest import mock

from laglens.core import shell as shell_mod
from laglens.core.shell import Shell, ShellError


class TestShell(unittest.TestCase):
    def test_dry_run_records_and_does_not_execute(self):
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "m")
            sh = Shell(dry_run=True)
            out = sh.run(["touch", marker])
            self.assertEqual(out, "")
            self.assertFalse(os.path.exists(marker))
            self.assertEqual(sh.history, [f"touch {marker}"])

    def test_real_run_read_ok(self):
        sh = Shell(dry_run=False)
        self.assertEqual(sh.run(["echo", "hi"]).strip(), "hi")
        self.assertEqual(sh.read(["echo", "x"]).strip(), "x")
        self.assertTrue(sh.ok([sys.executable, "-c", "pass"]))
        self.assertFalse(sh.ok([sys.executable, "-c", "raise SystemExit(3)"]))
        self.assertEqual(sh.read([sys.executable, "-c", "raise SystemExit(3)"]), "")
        self.assertEqual(sh.read(["definitely-not-a-binary-xyz"]), "")

    def test_read_executes_in_dry_run(self):
        self.assertEqual(Shell(dry_run=True).read(["echo", "r"]).strip(), "r")

    def test_check_raises_on_failure(self):
        sh = Shell(dry_run=False)
        with self.assertRaises(ShellError):
            sh.run([sys.executable, "-c", "raise SystemExit(2)"], check=True)
        self.assertEqual(sh.run([sys.executable, "-c", "raise SystemExit(2)"]), "")

    def test_timeout(self):
        with mock.patch.object(shell_mod, "TIMEOUT_S", 0.3):
            sh = Shell(dry_run=False)
            with self.assertRaises(ShellError):
                sh.run([sys.executable, "-c", "import time; time.sleep(5)"], check=True)
            self.assertEqual(sh.read([sys.executable, "-c", "import time; time.sleep(5)"]), "")

    def test_netns_and_ssh_prefixes(self):
        sh = Shell(dry_run=True, netns="ll-gw")
        sh.run(["tc", "qdisc", "show"])
        self.assertEqual(sh.history, ["ip netns exec ll-gw tc qdisc show"])
        sh = Shell(dry_run=True, ssh="root@192.0.2.3")
        sh.run(["iw", "dev", "wlan0", "station", "dump"])
        self.assertEqual(sh.history, ["ssh -o BatchMode=yes -- root@192.0.2.3 "
                                      "'iw dev wlan0 station dump'"])

    def test_argv_only_and_injection_rejected(self):
        sh = Shell(dry_run=True)
        with self.assertRaises(TypeError):
            sh.run("tc qdisc show")
        with self.assertRaises(ValueError):
            Shell(dry_run=True, netns="x; reboot")
        with self.assertRaises(ValueError):
            Shell(dry_run=True, ssh="-oProxyCommand=id")
        with mock.patch("subprocess.run") as m:
            m.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            Shell(dry_run=False).run(["echo", "a; rm -rf /"])
            self.assertIs(m.call_args.kwargs["shell"], False)
            self.assertEqual(m.call_args.args[0], ["echo", "a; rm -rf /"])


if __name__ == "__main__":
    unittest.main()
