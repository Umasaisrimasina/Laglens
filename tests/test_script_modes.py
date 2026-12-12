"""Scripts the docs tell the user to run directly must be executable in the git index (mode 100755).
A 100644 script fails on the VM with "Permission denied" under sudo."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRS = ("lab", "deploy", "scripts", "clients", "ml/generators")


class ScriptModeTest(unittest.TestCase):
    def test_shell_scripts_executable_in_index(self):
        if shutil.which("git") is None:
            self.skipTest("git not available")
        out = subprocess.run(["git", "ls-files", "-s", "--", *DIRS], cwd=ROOT,
                             capture_output=True, text=True)
        if out.returncode != 0:
            self.skipTest("not a git checkout")
        scripts = []
        bad = []
        for line in out.stdout.splitlines():
            meta, path = line.split("\t", 1)
            if not path.endswith(".sh"):
                continue
            scripts.append(path)
            if meta.split()[0] != "100755":
                bad.append(path)
        self.assertTrue(scripts, "no shell scripts found")
        self.assertEqual(bad, [], "not executable in git index (run git update-index --chmod=+x): %s" % bad)


if __name__ == "__main__":
    unittest.main()
