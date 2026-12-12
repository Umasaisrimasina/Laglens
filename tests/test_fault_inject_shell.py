"""Shell-level tests for lab/fault_inject.sh with stubbed tools (no root, no Linux)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "lab" / "fault_inject.sh"

STUB = """#!/usr/bin/env bash
echo "$(basename "$0") $*" >> "$STUB_LOG"
if [[ $(basename "$0") == ip && "$*" == "netns list" ]]; then
  [[ -n ${STUB_UP:-} ]] && echo ll-rtr
fi
exit 0
"""
DATE = """#!/usr/bin/env bash
if [[ ${1:-} == +%s* ]]; then
  n=$(cat "$STUB_CLOCK" 2>/dev/null || echo 1000); echo $((n + 10)) > "$STUB_CLOCK"; echo "$n.0"
else exec /bin/date "$@"; fi
"""


class FaultInjectShellTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        for name in ("tc", "ip", "modprobe", "nft", "conntrack", "jq", "iperf3", "sleep"):
            (self.bin / name).write_text(STUB)
        (self.bin / "date").write_text(DATE)
        # the laglens daemon (ip netns exec ... --no-dashboard) must stay alive until disarmed
        (self.bin / "ip").write_text(STUB.replace(
            "exit 0", 'if [[ "$*" == *--no-dashboard* ]]; then exec /bin/sleep 120; fi\n'
            'if [[ "$*" == *iperf3* && -n ${STUB_IPERF_FAIL:-} ]]; then exit 1; fi\nexit 0'))
        # records the stability.py argv, then runs the real python
        (self.bin / "python3").write_text(
            '#!/usr/bin/env bash\n[[ "$*" == *stability.py* ]] && echo "stability $*" >> "$STUB_LOG"\n'
            'exec "$REAL_PY" "$@"\n')
        for f in self.bin.iterdir():
            f.chmod(0o755)
        self.log = t / "stub.log"
        self.log.write_text("")
        self.out = t / "out"

    def call(self, up=True, **env_extra):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log),
               "STUB_CLOCK": str(Path(self.tmp.name) / "clock"), "HOME": self.tmp.name,
               "OUT": str(self.out), "IDLE_S": "1", "LOAD_S": "40", "STEP_AT": "5",
               "ALLOW_NO_NETEM": "1", "REAL_PY": sys.executable}  # stubbed tc has no netem
        if up:
            env["STUB_UP"] = "1"
        env.update(env_extra)
        return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True,
                              timeout=60)

    def test_testbed_not_up_fails_without_creating_run_dir(self):
        r = self.call(up=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not up", r.stderr)
        self.assertFalse(self.out.exists())

    def test_run_writes_timeline_stability_and_resets_isp(self):
        r = self.call(STEP_BACK_AT="20")
        self.assertEqual(r.returncode, 0, r.stderr)
        dirs = list(self.out.iterdir())
        self.assertEqual(len(dirs), 1)
        d = dirs[0]
        self.assertTrue(d.name.endswith("-fault-laglens"))
        tl = (d / "timeline.txt").read_text()
        for name in ("load_start", "isp_step", "isp_step_back", "load_end"):
            self.assertIn(name, tl)
        self.assertTrue((d / "stability.json").exists())
        line = next(l for l in self.log.read_text().splitlines() if l.startswith("stability "))
        self.assertIn("--cap-kbit 90000", line)    # DOWN 100mbit x shape_frac 0.9
        self.assertIn("--back-isp-kbit 100000", line)
        self.assertIn("--step-ts", line)           # the step timestamp is passed through
        # SHAPE_FRAC in the environment must not change the cap
        self.log.write_text("")
        r = self.call(STEP_BACK_AT="20", SHAPE_FRAC="0.5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--cap-kbit 90000", self.log.read_text())
        self.assertEqual(len(list(self.out.iterdir())), 2)   # same-second runs get -2, not a collision
        calls = self.log.read_text()
        tbf = [l for l in calls.splitlines() if "tbf rate" in l and "dev i0" in l]
        self.assertEqual([l.split("rate ")[1].split()[0] for l in tbf],
                         ["100mbit", "20mbit", "100mbit", "100mbit"])   # start, step, back, cleanup

    def test_iperf3_failure_marks_run_failed_and_keeps_evidence(self):
        r = self.call(STUB_IPERF_FAIL="1")
        self.assertNotEqual(r.returncode, 0)
        d = next(self.out.iterdir())
        m = (d / "manifest.txt").read_text()
        self.assertIn("status=failed", m)
        self.assertIn("iperf3 load exited 1", m)
        self.assertTrue((d / "timeline.txt").exists())   # evidence kept

    def test_success_records_status_ok(self):
        r = self.call()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("status=ok", (next(self.out.iterdir()) / "manifest.txt").read_text())

    def test_missing_netem_fails_idle_check_and_keeps_evidence(self):
        r = self.call(ALLOW_NO_NETEM="0")
        self.assertNotEqual(r.returncode, 0)
        d = next(self.out.iterdir())
        m = (d / "manifest.txt").read_text()
        self.assertIn("idle RTT check failed", m)
        self.assertIn("status=failed", m)
        self.assertTrue((d / "isp_qdisc_start.txt").exists())

    def test_bad_settings_rejected(self):
        r = self.call(STEP_AT="50")
        self.assertNotEqual(r.returncode, 0)
        r = self.call(STEP_BACK_AT="3")
        self.assertNotEqual(r.returncode, 0)

    def test_load_and_step_dir_combos_rejected(self):
        for env, msg in (({"LOAD_DIR": "sideways"}, "LOAD_DIR"), ({"STEP_DIR": "left"}, "STEP_DIR"),
                         ({"STEP_DIR": "up"}, "STEP_DIR=up needs"),
                         ({"LOAD_DIR": "up"}, "STEP_DIR=down needs")):
            r = self.call(**env)
            self.assertNotEqual(r.returncode, 0, env)
            self.assertIn(msg, r.stderr)
            self.assertFalse(self.out.exists(), env)   # rejected before a run dir exists

    def test_upload_step_passes_up_direction_and_rates(self):
        r = self.call(LOAD_DIR="up", STEP_DIR="up", STEP_TO="5mbit", STEP_BACK_AT="20")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = next(self.out.iterdir())
        line = next(l for l in self.log.read_text().splitlines() if l.startswith("stability "))
        self.assertIn("--dir up", line)
        self.assertIn("--isp-kbit 5000", line)
        self.assertIn("--back-isp-kbit 20000", line)
        self.assertIn("--cap-kbit 18000", line)          # UP 20mbit x shape_frac 0.9
        self.assertIn("--step-ts", line)                 # the step timestamp is passed through
        calls = self.log.read_text()
        self.assertIn("-P 4 -t 40 -J", calls)
        self.assertNotIn(" -R ", calls)                   # upload only: no reverse download
        self.assertIn("LOAD_DIR=up STEP_DIR=up", (d / "manifest.txt").read_text())
        self.assertTrue((d / "stability_other.json").exists())

    def test_both_loads_use_two_servers_and_default_meta_has_dirs(self):
        r = self.call(LOAD_DIR="both")
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.log.read_text()
        self.assertIn("-p 5202", calls)
        self.assertIn(" -R ", calls)
        self.assertIn("LOAD_DIR=both STEP_DIR=down", (next(self.out.iterdir()) / "manifest.txt").read_text())
        line = next(l for l in calls.splitlines() if l.startswith("stability "))
        self.assertIn("--dir down", line)


if __name__ == "__main__":
    unittest.main()
