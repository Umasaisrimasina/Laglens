"""Shell tests for lab/run_matrix.sh retries (python3 stubbed; no root, no Linux, temp results)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / "lab" / "run_matrix.sh"

# Stub for `python3 -m scenarios.runner`: fails the first $STUB_FAILS calls (exit $STUB_RC, leaving
# a status=failed run dir like the real runner), then succeeds with status=ok.
PY_STUB = """#!/usr/bin/env bash
args=("$@"); res=results; date=x; arm=x; k=1
for ((i = 0; i < ${#args[@]}; i++)); do
  case ${args[i]} in --results) res=${args[i+1]};; --date) date=${args[i+1]};;
    --arm) arm=${args[i+1]};; --run) k=${args[i+1]};; esac
done
out="$res/$date/emulated/S1/$arm/run$k"
n=$(cat "$STUB_COUNT" 2>/dev/null || echo 0); n=$((n + 1)); echo $n > "$STUB_COUNT"
echo "call $n $*" >> "$STUB_LOG"
if [[ -n ${STUB_SKIP:-} ]]; then echo "arm autorate skipped: no dir" >&2; exit 1; fi
mkdir -p "$out"
if (( n <= ${STUB_FAILS:-0} )); then
  echo "status=failed" > "$out/manifest.txt"; echo "attempt $n" > "$out/evidence.txt"
  echo "runner: boom $n" >&2; exit "${STUB_RC:-1}"
fi
echo "status=ok" > "$out/manifest.txt"; echo "EMULATED ok: $out"
"""


class MatrixRetryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        (self.bin / "python3").write_text(PY_STUB)
        (self.bin / "python3").chmod(0o755)
        self.res = t / "results"
        self.log = t / "stub.log"
        self.count = t / "count"

    def call(self, *args, fails=0, rc=1, skip="", arms="none"):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log),
               "STUB_COUNT": str(self.count), "STUB_FAILS": str(fails), "STUB_RC": str(rc),
               "STUB_SKIP": skip, "MATRIX_SKIP_PRIV_CHECK": "1", "MATRIX_RETRY_PAUSE": "0",
               "HOME": self.tmp.name}
        if getattr(self, "testbed", None):
            env["MATRIX_TESTBED"] = str(self.testbed)
        argv = ["bash", str(MATRIX), "--scenarios", "S1", "--arms", arms, "--runs", "1",
                "--date", "20260101", "--results", str(self.res), *args]
        try:
            return subprocess.run(argv, env=env, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired as e:
            self.fail(f"run_matrix.sh hung for 60 s: {e.stderr}")

    def calls(self):
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0

    def day(self):
        return self.res / "20260101"

    def cell(self, arm="none"):
        return self.day() / "emulated" / "S1" / arm

    def asides(self):
        return sorted(p.name for p in self.cell().glob("run1.failed-*"))

    def stub_testbed(self):
        tb = Path(self.tmp.name) / "testbed_stub.sh"
        tb.write_text('#!/usr/bin/env bash\necho "testbed $*" >> "$STUB_LOG"\n')
        tb.chmod(0o755)
        self.testbed = tb

    def testbed_calls(self):
        if not self.log.exists():
            return []
        return [ln for ln in self.log.read_text().splitlines() if ln.startswith("testbed")]

    def test_testbed_down_runs_once_after_the_last_run(self):
        self.stub_testbed()
        r = self.call("--runs", "2", arms="none,static")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = self.log.read_text().splitlines()
        self.assertEqual(self.testbed_calls(), ["testbed down"])
        self.assertTrue(lines[-1].startswith("testbed down"), lines)   # after every runner call
        self.assertEqual(self.calls() - 1, 4)

    def test_testbed_down_runs_after_a_failed_matrix(self):
        self.stub_testbed()
        r = self.call("--retries", "0", fails=99)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.testbed_calls(), ["testbed down"])

    def test_dry_run_does_not_tear_down(self):
        self.stub_testbed()
        r = self.call("--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.testbed_calls(), [])

    def test_fails_twice_then_succeeds_with_two_retries(self):
        r = self.call("--retries", "2", fails=2)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), 3)
        self.assertIn("status=ok", (self.cell() / "run1" / "manifest.txt").read_text())
        self.assertEqual(len(self.asides()), 2)     # two failed attempts kept, distinct names
        kept = sorted((self.cell() / a / "evidence.txt").read_text() for a in self.asides())
        self.assertEqual(kept, ["attempt 1\n", "attempt 2\n"])
        self.assertIn("ok on attempt 3/3", (self.day() / "matrix_failures.txt").read_text())

    def test_always_failing_is_bounded_and_listed(self):
        r = self.call("--retries", "2", fails=99)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls(), 3)           # 1 + 2 retries, then stop
        self.assertIn("3 of 3 attempts", r.stderr)
        text = (self.day() / "matrix_failures.txt").read_text()
        self.assertEqual(text.count("exit=1"), 3)
        self.assertEqual(len(self.asides()), 2)
        self.assertIn("status=failed", (self.cell() / "run1" / "manifest.txt").read_text())

    def test_default_is_one_retry(self):
        r = self.call(fails=99)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls(), 2)

    def test_retries_zero_means_no_retry(self):
        r = self.call("--retries", "0", fails=1)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls(), 1)
        self.assertEqual(self.asides(), [])

    def test_usage_error_exit_is_not_retried(self):
        r = self.call("--retries", "3", fails=99, rc=2)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls(), 1)

    def test_skipped_arm_is_not_retried(self):
        r = self.call("--retries", "3", skip="1", arms="autorate")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.calls(), 1)
        self.assertIn("arm autorate skipped", (self.day() / "skipped.txt").read_text())

    def test_retries_validated_and_shown_in_dry_run(self):
        r = self.call("--retries", "6")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--retries", r.stderr)
        r = self.call("--retries", "3", "--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertIn("retries=3", r.stdout)

    def test_existing_failed_run_is_moved_aside_not_overwritten(self):
        run1 = self.cell() / "run1"
        run1.mkdir(parents=True)
        (run1 / "manifest.txt").write_text("status=failed\n")
        (run1 / "evidence.txt").write_text("old")
        r = self.call("--retries", "0")
        self.assertEqual(r.returncode, 0, r.stderr)
        (aside,) = self.asides()
        self.assertEqual((self.cell() / aside / "evidence.txt").read_text(), "old")


# chown stub: record args; never fail. id stub: echo a group for `id -gn USER`.
CHOWN_STUB = """#!/usr/bin/env bash
echo "chown $*" >> "$STUB_LOG"
exit 0
"""
ID_STUB = """#!/usr/bin/env bash
echo "id $*" >> "$STUB_LOG"
if [[ $1 == -gn ]]; then echo staff; fi
exit 0
"""


class MatrixGiveBackTest(unittest.TestCase):
    """Under sudo the matrix hands results/<date> back to $SUDO_USER on every exit path.

    EUID is readonly and this test is not root, so (like test_testbed_shell.py's give_back
    test) we run a copy of the script with $EUID replaced by 0 to take the sudo branch, and
    assert via a stub `chown` on PATH that the right command is issued (not real ownership).
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        (self.bin / "python3").write_text(PY_STUB)
        (self.bin / "chown").write_text(CHOWN_STUB)
        (self.bin / "id").write_text(ID_STUB)
        for name in ("python3", "chown", "id"):
            (self.bin / name).chmod(0o755)
        # A repo layout so $0-relative here/repo resolve and the scenario check passes.
        (t / "lab").mkdir()
        (t / "scenarios").mkdir()
        (t / "scenarios" / "S1.json").write_text("{}")
        self.script = t / "lab" / "run_matrix.sh"
        self.script.write_text(MATRIX.read_text().replace("$EUID", "0"))  # pretend root
        self.script.chmod(0o755)
        self.res = t / "results"
        self.log = t / "stub.log"
        self.count = t / "count"

    def call(self, *args, fails=0):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log),
               "STUB_COUNT": str(self.count), "STUB_FAILS": str(fails), "STUB_RC": "1",
               "STUB_SKIP": "", "MATRIX_SKIP_PRIV_CHECK": "1", "MATRIX_RETRY_PAUSE": "0",
               "SUDO_USER": "uma", "HOME": self.tmp.name}
        argv = ["bash", str(self.script), "--scenarios", "S1", "--arms", "none", "--runs", "1",
                "--date", "20260101", "--results", str(self.res), "--retries", "0", *args]
        try:
            return subprocess.run(argv, env=env, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired as e:
            self.fail(f"run_matrix.sh hung for 60 s: {e.stderr}")

    def chowns(self):
        if not self.log.exists():
            return []
        return [ln for ln in self.log.read_text().splitlines() if ln.startswith("chown")]

    def test_successful_run_chowns_day_back_to_sudo_user(self):
        r = self.call(fails=0)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.chowns(), [f"chown -h uma:staff {self.res}",
                                         f"chown -R uma:staff {self.res}/20260101"])

    def test_failing_run_still_chowns_day(self):
        r = self.call(fails=99)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(self.chowns(), [f"chown -h uma:staff {self.res}",
                                         f"chown -R uma:staff {self.res}/20260101"])

    def test_existing_results_root_is_not_chowned(self):
        self.res.mkdir()
        r = self.call(fails=0)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.chowns(), [f"chown -R uma:staff {self.res}/20260101"])

    def test_nested_new_results_root_chowns_each_created_dir_only(self):
        self.res = self.res.parent / "a" / "b"
        r = self.call(fails=0)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.chowns(), [f"chown -h uma:staff {self.res.parent}",
                                         f"chown -h uma:staff {self.res}",
                                         f"chown -R uma:staff {self.res}/20260101"])

    def test_dry_run_does_not_chown(self):
        r = self.call("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.chowns(), [])


if __name__ == "__main__":
    unittest.main()
