"""Shell-level regression tests for lab/testbed.sh router_mode (stubbed tools, no root, no Linux)."""
import os
import subprocess
import tempfile
import time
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


IP_STUB = """#!/usr/bin/env bash
echo "ip $*" >> "$STUB_LOG"
case "$*" in
  *" iperf3 "*) exit "${STUB_IPERF_RC:-0}";;
  *"--reset"*) exit 0;;
  *" laglens"*)
    [[ -n ${STUB_DAEMON_EARLY:-} ]] && exit "${STUB_DAEMON_RC:-0}"
    /bin/sleep 3; exit "${STUB_DAEMON_RC:-0}";;
esac
exit 0
"""


class RunShellTest(unittest.TestCase):
    """run(): background failures must fail the run, clean up, and never reuse a result dir."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        for name in ("tc", "modprobe", "nft", "conntrack", "jq", "iperf3", "sleep", "python3"):
            (self.bin / name).write_text(STUB)
            (self.bin / name).chmod(0o755)
        (self.bin / "ip").write_text(IP_STUB)
        (self.bin / "ip").chmod(0o755)
        (self.bin / "date").write_text(
            '#!/usr/bin/env bash\n[[ "$1" == +%Y%m%d-%H%M%S ]] && { echo 20260101-000000; exit 0; }\n'
            'exec /bin/date "$@"\n')
        (self.bin / "date").chmod(0o755)
        self.log = t / "stub.log"
        self.log.write_text("")
        self.out = t / "out"

    def call(self, *modes, **env_extra):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log),
               "HOME": self.tmp.name, "OUT": str(self.out), "LOAD_S": "4", "IDLE_S": "1",
               "ALLOW_NO_NETEM": "1"}  # stubbed tc has no netem and the idle probe is empty
        env.update({k: str(v) for k, v in env_extra.items()})
        script = f'source "{TESTBED}"; ' + "; ".join(f"run {m}" for m in modes)
        try:
            return subprocess.run(["bash", "-c", script], env=env, capture_output=True,
                                  text=True, timeout=60)
        except subprocess.TimeoutExpired as e:
            self.fail(f"run hung for 60 s: {e.stderr}")

    def dirs(self):
        return sorted(p for p in self.out.iterdir())

    def manifest(self, d):
        return (d / "manifest.txt").read_text()

    def lines(self):
        return self.log.read_text().splitlines()

    def test_success_records_status_ok(self):
        r = self.call("none")
        self.assertEqual(r.returncode, 0, r.stderr)
        (d,) = self.dirs()
        self.assertIn("status=ok", self.manifest(d))

    def test_iperf3_failure_fails_run_and_cleans_up(self):
        r = self.call("cake", STUB_IPERF_RC=9)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("iperf3 load exited 9", r.stderr)
        (d,) = self.dirs()
        m = self.manifest(d)
        self.assertIn("status=failed", m)
        self.assertNotIn("status=ok", m)
        self.assertTrue((d / "idle_rtt.txt").exists())     # evidence is kept
        after = self.lines()[-6:]
        self.assertTrue(any("link del ifb-wan" in ln for ln in after), after)
        self.assertTrue(any("qdisc del dev r1 root" in ln for ln in after), after)

    def test_laglens_daemon_ok(self):
        r = self.call("laglens")
        self.assertEqual(r.returncode, 0, r.stderr)
        (d,) = self.dirs()
        self.assertIn("status=ok", self.manifest(d))
        self.assertFalse((d / "daemon.pid").exists())

    def test_laglens_daemon_early_exit_fails_run(self):
        r = self.call("laglens", STUB_DAEMON_EARLY=1)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("daemon exited before the load ended", r.stderr)
        (d,) = self.dirs()
        self.assertIn("status=failed", self.manifest(d))
        self.assertTrue(any("link del ifb-wan" in ln for ln in self.lines()[-6:]))

    def test_laglens_daemon_nonzero_exit_fails_run(self):
        r = self.call("laglens", STUB_DAEMON_RC=5)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("daemon exited 5", r.stderr)
        (d,) = self.dirs()
        self.assertIn("status=failed", self.manifest(d))

    def test_same_second_runs_do_not_collide(self):
        r = self.call("none", "none")      # the date stub returns one timestamp for both
        self.assertEqual(r.returncode, 0, r.stderr)
        names = [d.name for d in self.dirs()]
        self.assertEqual(names, ["20260101-000000-none", "20260101-000000-none-2"])
        for d in self.dirs():
            self.assertEqual(self.manifest(d).count("status=ok"), 1)

    def test_router_mode_failure_marks_run_failed(self):
        r = self.call("cake", STUB_FAIL="filter add")
        self.assertEqual(r.returncode, 7)
        (d,) = self.dirs()
        self.assertIn("status=failed", self.manifest(d))


TC_STUB = """#!/usr/bin/env bash
echo "$(basename "$0") $*" >> "$STUB_LOG"
if [[ "$*" == *"qdisc show dev i1"* ]]; then printf '%s\\n' "${STUB_I1_QDISC:-}"; exit 0; fi
if [[ "$*" == *"qdisc show"* ]]; then printf '%s\\n' "${STUB_ISP_QDISC:-qdisc tbf 8001: dev i0 root}"; exit 0; fi
exit 0
"""


class NetemGuardShellTest(unittest.TestCase):
    """isp_line keeps a netem root on i1; check_base_rtt, record_isp, give_back, DLOG0."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Path(self.tmp.name)
        self.bin = self.t / "bin"
        self.bin.mkdir()
        for name in ("ip", "nft", "conntrack", "jq", "iperf3", "sysctl", "sleep", "chown", "id"):
            (self.bin / name).write_text(STUB)
            (self.bin / name).chmod(0o755)
        (self.bin / "tc").write_text(TC_STUB)
        (self.bin / "tc").chmod(0o755)
        self.log = self.t / "stub.log"
        self.log.write_text("")
        self.run_dir = self.t / "run"
        self.run_dir.mkdir()

    def sh(self, body, **env_extra):
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log),
               "HOME": self.tmp.name}
        env.update({k: str(v) for k, v in env_extra.items()})
        return subprocess.run(["bash", "-c", f'source "{TESTBED}"; {body}'], env=env,
                              capture_output=True, text=True, timeout=20)

    def lines(self):
        return self.log.read_text().splitlines()

    def tbf(self, dev):
        return [ln for ln in self.lines() if "tbf rate" in ln and f"dev {dev}" in ln]

    def test_isp_line_leaves_netem_root_on_i1_and_replaces_i0(self):
        r = self.sh('isp_line 50mbit 10mbit', STUB_I1_QDISC="qdisc netem 8002: root delay 10ms")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.tbf("i0")), 1)
        self.assertEqual(self.tbf("i1"), [])

    def test_isp_line_replaces_i1_without_netem(self):
        r = self.sh('isp_line 50mbit 10mbit', STUB_I1_QDISC="qdisc tbf 8001: root")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.tbf("i0")), 1)
        self.assertEqual(len(self.tbf("i1")), 1)

    def test_up_adds_netem_before_the_line_rate(self):
        r = self.sh('up')
        self.assertEqual(r.returncode, 0, r.stderr)
        ls = self.lines()
        netem = next(i for i, ln in enumerate(ls) if "netem delay" in ln)
        line = next(i for i, ln in enumerate(ls) if "tbf rate" in ln)
        self.assertLess(netem, line)

    def test_up_sets_conntrack_acct_in_ll_rtr(self):
        r = self.sh('up')
        self.assertEqual(r.returncode, 0, r.stderr)
        acct = [ln for ln in self.lines() if "nf_conntrack_acct=1" in ln and "ll-rtr" in ln]
        self.assertTrue(acct, self.lines())

    def idle(self, text):
        f = self.t / "idle.txt"
        f.write_text(text)
        return f

    def start_rec(self, text):
        (self.run_dir / "isp_qdisc_start.txt").write_text(text)

    def check(self, idle, **env):
        return self.sh(f'check_base_rtt "{idle}" "{self.run_dir}"', **env)

    def test_check_fails_without_netem_record(self):
        self.start_rec("# start 1\nqdisc tbf 8001: dev i0 root\n")
        r = self.check(self.idle("10.5\n10.6\n"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no netem", r.stderr)

    def test_check_fails_with_no_samples(self):
        self.start_rec("qdisc netem 8002: dev i1 root delay 10ms\n")
        r = self.check(self.idle(""))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no idle RTT samples", r.stderr)

    def test_check_fails_when_p50_below_half_base_delay(self):
        self.start_rec("qdisc netem 8002: dev i1 root delay 10ms\n")
        r = self.check(self.idle("0.1\n0.2\n0.2\n9\n0.3\n"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("below half", r.stderr)

    def test_check_passes_with_normal_idle(self):
        self.start_rec("qdisc netem 8002: dev i1 root delay 10ms\n")
        r = self.check(self.idle("10.5\n10.6\n10.4\n"))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_check_skipped_with_allow_no_netem_or_zero_base(self):
        self.start_rec("qdisc tbf 8001: dev i0 root\n")
        bad = self.idle("0.1\n")
        self.assertEqual(self.check(bad, ALLOW_NO_NETEM="1").returncode, 0)
        self.assertEqual(self.check(bad, BASE_DELAY="0").returncode, 0)
        self.assertEqual(self.check(bad, BASE_DELAY="0ms").returncode, 0)

    def test_base_ms(self):
        r = self.sh('for v in 10ms 2.5ms 0 20 5s ""; do BASE_DELAY=$v base_ms; done')
        self.assertEqual(r.stdout.split(), ["10", "2.5", "0", "0", "0", "0"])

    def test_record_isp_writes_stamped_snapshot_and_never_fails(self):
        r = self.sh(f'record_isp "{self.run_dir}" start; record_isp "/nonexistent/x" end',
                    STUB_ISP_QDISC="qdisc netem 8002: dev i1 root delay 10ms")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.run_dir / "isp_qdisc_start.txt").read_text()
        self.assertRegex(text, r"^# start \d+\n")
        self.assertIn("netem", text)

    def test_give_back_passes_user_and_group_to_chown(self):
        (self.bin / "id").write_text('#!/usr/bin/env bash\nif [[ $1 == -gn ]]; then echo staff; else echo 0; fi\n')
        r = self.sh(f'eval "$(declare -f give_back | sed \'s/\\$EUID/0/\')"; '   # EUID is readonly: pretend root
                    f'give_back "{self.run_dir}" 1 "{self.t}/out"', SUDO_USER="uma")
        self.assertEqual(r.returncode, 0, r.stderr)
        ch = [ln for ln in self.lines() if ln.startswith("chown")]
        self.assertEqual(ch, [f"chown -R uma:staff {self.run_dir}", f"chown uma:staff {self.t}/out"])

    def test_dlog0_prints_nothing_when_decisions_log_is_missing(self):
        r = self.sh('here=/nonexistent/lab; '
                    'DLOG0=$({ wc -l < "$here/../results/live/decisions.jsonl"; } 2>/dev/null || echo 0); '
                    'echo "DLOG0=$DLOG0"')
        self.assertEqual(r.stderr, "")
        self.assertEqual(r.stdout.strip(), "DLOG0=0")

    def test_router_mode_laglens_missing_log_is_quiet(self):
        (self.bin / "python3").write_text(STUB)
        (self.bin / "python3").chmod(0o755)
        r = self.sh(f'here={self.t}/lab; mkdir -p "$here"; router_mode laglens "{self.run_dir}"')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("No such file", r.stderr)


if __name__ == "__main__":
    unittest.main()


class IperfServerTeardownTest(unittest.TestCase):
    """`down` stops the iperf3 -s -D that `up` started (pid file only), nothing else."""

    IP = """#!/usr/bin/env bash
if [[ "$1 $2 ${4:-}" == "netns exec iperf3" ]]; then shift 3; exec "$@"; fi
exit 0
"""
    # fake daemon: records its pid in the -I file and stays alive, like iperf3 -s -D -I
    IPERF = """#!/usr/bin/env bash
if [[ ${1:-} == -s && ${2:-} == --child ]]; then
  echo $$ >> "$STUB_IPERF_PIDS"; echo $$ > "$3"; while :; do /bin/sleep 1; done
fi
while [[ $# -gt 0 ]]; do [[ $1 == -I ]] && pidfile=$2; shift; done
"$0" -s --child "$pidfile" >/dev/null 2>&1 &
exit 0
"""

    # ps stub (no /proc on macOS): pids the fake iperf3 started look like `iperf3 -s -D`
    PS = """#!/usr/bin/env bash
if grep -qx "$2" "$STUB_IPERF_PIDS" 2>/dev/null; then echo "iperf3 -s -D"; else echo "sleep 30"; fi
"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.bin = t / "bin"
        self.bin.mkdir()
        for name, body in (("ip", self.IP), ("iperf3", self.IPERF), ("ps", self.PS)):
            (self.bin / name).write_text(body)
            (self.bin / name).chmod(0o755)
        for name in ("tc", "nft", "conntrack", "jq", "modprobe"):
            (self.bin / name).write_text("#!/usr/bin/env bash\nexit 0\n")
            (self.bin / name).chmod(0o755)
        self.pidfile = t / "srv.pid"
        self.env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": str(t),
                    "LL_SRV_PIDFILE": str(self.pidfile), "STUB_IPERF_PIDS": str(t / "iperf.pids")}
        self.procs, self.popens = [], []
        self.addCleanup(self.reap)

    def reap(self):
        for p in self.procs:
            try:
                os.kill(p, 9)
            except OSError:
                pass
        for p in self.popens:
            p.wait(timeout=5)

    def sh(self, body):
        return subprocess.run(["bash", "-c", f'source "{TESTBED}"; {body}'], env=self.env,
                              capture_output=True, text=True, timeout=30)

    def alive(self, pid):
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def start_fake(self):
        r = self.sh('ip netns exec ll-srv iperf3 -s -D -I "$SRV_PIDFILE"')
        self.assertEqual(r.returncode, 0, r.stderr)
        for _ in range(50):
            if self.pidfile.exists() and self.pidfile.read_text().strip():
                break
            time.sleep(0.1)
        pid = int(self.pidfile.read_text())
        self.procs.append(pid)
        return pid

    def test_stop_srv_kills_recorded_server_and_pidfile(self):
        pid = self.start_fake()
        self.assertTrue(self.alive(pid))
        r = self.sh("stop_srv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.alive(pid))
        self.assertFalse(self.pidfile.exists())

    def test_down_stops_server(self):
        pid = self.start_fake()
        r = self.sh("main down")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.alive(pid))

    def test_other_iperf3_server_is_left_alone(self):
        """A second iperf3 server (the system service) that is not in our pid file survives."""
        other = subprocess.Popen([str(self.bin / "iperf3"), "-s", "--child",
                                  str(Path(self.tmp.name) / "sys.pid")], env=self.env)
        self.procs.append(other.pid)
        self.popens.append(other)
        time.sleep(0.3)
        pid = self.start_fake()
        self.sh("stop_srv")
        self.assertFalse(self.alive(pid))
        self.assertIsNone(other.poll())

    def test_recycled_pid_that_is_not_iperf3_is_not_killed(self):
        victim = subprocess.Popen(["/bin/sleep", "30"])
        self.procs.append(victim.pid)
        self.popens.append(victim)
        self.pidfile.write_text(f"{victim.pid}\n")
        r = self.sh("stop_srv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(victim.poll())
        self.assertFalse(self.pidfile.exists())

    def test_missing_pidfile_is_ok(self):
        r = self.sh("stop_srv")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_up_records_pid_and_replaces_old_server(self):
        first = self.start_fake()
        r = self.sh("DOWN=100mbit; UP=20mbit; BASE_DELAY=10ms; sleep() { :; }; up")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.alive(first))
        for _ in range(50):
            if self.pidfile.exists() and self.pidfile.read_text().strip():
                break
            time.sleep(0.1)
        new = int(self.pidfile.read_text())
        self.procs.append(new)
        self.assertNotEqual(new, first)
        self.assertTrue(self.alive(new))
