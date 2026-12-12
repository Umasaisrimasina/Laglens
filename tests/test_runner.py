"""Scenario runner with a fake executor (spec 06 task 1). No root, no network."""
import json
import tempfile
import unittest
from pathlib import Path

from scenarios import runner
from scenarios.data_budget import DataBudget

S1 = {"name": "S1", "steps": [
    {"op": "reset"}, {"op": "set_arm"},
    {"op": "idle_probe", "seconds": 10},
    {"op": "start_load", "kind": "iperf3_download", "seconds": 30, "streams": 4,
     "bitrate_mbps": 8},
    {"op": "probe", "seconds": 28},
    {"op": "stop"}, {"op": "collect"}, {"op": "summarize"}]}

S2 = {"name": "S2", "steps": [
    {"op": "reset"}, {"op": "set_arm"},
    {"op": "start_load", "seconds": 60},
    {"op": "inject", "at_s": 10, "action": "step_rate", "rate": "20mbit",
     "truth": "LINE_DOWN"},
    {"op": "inject", "at_s": 40, "action": "step_rate", "rate": "100mbit"},
    {"op": "probe", "seconds": 50},
    {"op": "stop"}, {"op": "summarize"}]}


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


class FakeExecutor(runner.Executor):
    def __init__(self, clock=None, fail_on=None):
        self.calls, self.clock, self.fail_on = [], clock, fail_on

    def _rec(self, ctx, op, step):
        self.calls.append(op)
        if op == self.fail_on:
            raise RuntimeError("boom")

    def reset(self, ctx, step): self._rec(ctx, "reset", step)
    def set_arm(self, ctx, step): self._rec(ctx, "set_arm", step)
    def start_load(self, ctx, step): self._rec(ctx, "start_load", step)
    def inject(self, ctx, step): self._rec(ctx, "inject:" + step["rate"], step)
    def stop(self, ctx, step): self._rec(ctx, "stop", step)
    def collect(self, ctx, step): self._rec(ctx, "collect", step)

    def idle_probe(self, ctx, step):
        self._rec(ctx, "idle_probe", step)
        (ctx.outdir / "idle_rtt.txt").write_text("10\n11\n")

    def probe(self, ctx, step):
        self._rec(ctx, "probe", step)
        if self.clock:
            self.clock.t += step["seconds"]  # the probe takes its time
        (ctx.outdir / "load_rtt.txt").write_text("12\n13\n")

    def summarize(self, ctx, step):
        self._rec(ctx, "summarize", step)
        (ctx.outdir / "summary.json").write_text(json.dumps({"label": "EMULATED (netns)"}))

    def versions(self):
        return {"kernel": "6.8.0-fake", "iperf3": "iperf 3.16"}

    def impairments(self, ctx):
        return ["tbf rate 100mbit latency 500ms", "netem delay 10ms"]


def manifest(path):
    return dict(l.split("=", 1) for l in (Path(path) / "manifest.txt").read_text().splitlines())


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def lab(self, sc, ex, clk=None, **kw):
        clk = clk or FakeClock()
        out = runner.run_dir(self.root, "20261212", "lab", sc["name"], "none", 1)
        return runner.run(sc, "lab", "none", 1, out, seed=7, executor=ex,
                          clock=clk.now, sleep=clk.sleep, date="20261212", **kw), out

    def test_step_order_outputs_and_manifest(self):
        ex = FakeExecutor()
        res, out = self.lab(S1, ex)
        self.assertEqual(ex.calls, ["reset", "set_arm", "idle_probe", "start_load",
                                    "probe", "stop", "collect", "summarize"])
        self.assertEqual(out, self.root / "20261212/emulated/S1/none/run1")
        for f in ("idle_rtt.txt", "load_rtt.txt", "summary.json", "manifest.txt",
                  "events.jsonl"):
            self.assertTrue((out / f).exists(), f)
        m = manifest(out)
        self.assertEqual((m["label"], m["seed"], m["kernel"], m["arm"], m["status"]),
                         ("EMULATED", "7", "6.8.0-fake", "none", "ok"))
        self.assertIn("netem delay 10ms", m["impairment_1"])
        self.assertEqual(m["version_iperf3"], "iperf 3.16")
        self.assertEqual(json.loads((out / "summary.json").read_text())["label"], "EMULATED")
        self.assertEqual(res["status"], "ok")

    def test_timed_injects_have_ground_truth(self):
        clk = FakeClock()
        ex = FakeExecutor(clk)
        _, out = self.lab(S2, ex, clk)
        self.assertEqual([c for c in ex.calls if c.startswith("inject")],
                         ["inject:20mbit", "inject:100mbit"])
        inj = [json.loads(l) for l in (out / "events.jsonl").read_text().splitlines()
               if '"event": "inject"' in l]
        self.assertEqual([e["at_s"] for e in inj], [10.0, 40.0])
        self.assertEqual(inj[0]["truth"], "LINE_DOWN")
        self.assertGreaterEqual(inj[0]["t_start"], 10.0)

    def test_step_failure_stops_and_records(self):
        ex = FakeExecutor(fail_on="collect")
        with self.assertRaises(runner.RunnerError):
            self.lab(S1, ex)
        self.assertEqual(ex.calls[-1], "stop")
        out = self.root / "20261212/emulated/S1/none/run1"
        self.assertEqual(manifest(out)["status"], "failed")
        self.assertIn("boom", manifest(out)["error"])

    def test_bad_scenario_rejected(self):
        with self.assertRaises(runner.RunnerError):
            runner.validate_scenario({"name": "X", "steps": [{"op": "nuke"}]})
        with self.assertRaises(runner.RunnerError):
            runner.validate_scenario({"name": "X", "steps": [{"op": "probe"}]})
        with self.assertRaises(runner.RunnerError):
            runner.validate_scenario({"name": "../x", "steps": [{"op": "stop"}]})

    def test_real_home_needs_vm_gate(self):
        day = self.root / "20261212"
        out = runner.run_dir(self.root, "20261212", "home", "S1", "none", 1)
        with self.assertRaises(runner.RunnerError):
            runner.run(S1, "home", "none", 1, out, executor=FakeExecutor(), day_dir=day)
        day.mkdir(parents=True)
        (day / "vm_gate.txt").write_text("G1 ok\ngate: FAIL (G4)\n")
        with self.assertRaises(runner.RunnerError):
            runner.run(S1, "home", "none", 1, out, executor=FakeExecutor(), day_dir=day)
        (day / "vm_gate.txt").write_text("gate: PASS\n")
        clk = FakeClock()
        runner.run(S1, "home", "none", 1, out, executor=FakeExecutor(), day_dir=day,
                   clock=clk.now, sleep=clk.sleep)
        self.assertEqual(out, day / "real_home/S1/none/run1")
        self.assertEqual(manifest(out)["label"], "REAL HOME")

    def test_sim_run_budget_and_fibre_tag(self):
        day = self.root / "20261212"
        day.mkdir(parents=True)
        (day / "vm_gate.txt").write_text("PASS\n")
        counter = {"b": 0}
        budget = DataBudget(day, counters=lambda w: counter["b"])
        out = runner.run_dir(self.root, "20261212", "home", "S1", "none", 1)
        clk = FakeClock()
        # fibre-tagged scenario is refused on a SIM
        with self.assertRaises(runner.RunnerError):
            runner.run(dict(S1, wan="fibre"), "home", "none", 1, out, executor=FakeExecutor(),
                       day_dir=day, budget=budget, sim="jio", wan_iface="usb0")
        # a normal capped run is recorded in data_usage.csv
        ex = FakeExecutor(clk)
        ex.probe = lambda ctx, st: counter.update(b=counter["b"] + 30_000_000)
        runner.run(S1, "home", "none", 1, out, executor=ex, day_dir=day, budget=budget,
                   sim="jio", wan_iface="usb0", clock=clk.now, sleep=clk.sleep)
        rows = (day / "data_usage.csv").read_text().splitlines()
        self.assertEqual(rows[0], "time,sim,run_id,run_mb,cumulative_mb")
        self.assertIn("jio,S1-none-run1,30.0,30.0", rows[1])
        # a run that would pass 1600 MB is refused before any step runs
        big = dict(S1, planned_mb=1600)
        ex2 = FakeExecutor()
        with self.assertRaises(runner.RunnerError):
            runner.run(big, "home", "none", 2, out.parent / "run2", executor=ex2, day_dir=day,
                       budget=budget, sim="jio", wan_iface="usb0")
        self.assertEqual(ex2.calls, [])

    def test_lab_executor_builds_argv(self):
        seen = []

        class R:
            stdout = "64 bytes time=10.5 ms\n64 bytes time=11.0 ms\n"

        ex = runner.LabExecutor(repo=self.root, run=lambda a, **k: seen.append(a) or R(),
                                popen=lambda a, **k: seen.append(a) or type(
                                    "P", (), {"wait": lambda s, timeout=None: 0})())
        ctx = runner.Context("S1", "lab", "static", 1, self.root, 0, "EMULATED", {})
        ex.set_arm(ctx, {})
        ex.start_load(ctx, {"seconds": 30})
        ex.idle_probe(ctx, {"seconds": 2})
        self.assertEqual(seen[0][1:], ["arm", "cake", str(self.root)])
        self.assertEqual(seen[1][:4], ["ip", "netns", "exec", "ll-cli"])
        self.assertIn("-R", seen[1])
        ex.stop(ctx, {})
        self.assertEqual((self.root / "idle_rtt.txt").read_text(), "10.5\n11.0\n")
        self.assertIn("-D", seen[2])

    def test_lab_executor_ping_writes_timestamps(self):
        seen = []

        class R:
            stdout = ("PING x\n"
                      "[1765540000.100000] 64 bytes from 10.0.0.1: icmp_seq=1 ttl=63 time=10.5 ms\n"
                      "[1765540000.145000] 64 bytes from 10.0.0.1: icmp_seq=3 ttl=63 time=11.0 ms\n")

        ex = runner.LabExecutor(repo=self.root, run=lambda a, **k: seen.append(a) or R())
        ctx = runner.Context("S2", "lab", "none", 1, self.root, 0, "EMULATED", {})
        ex.probe(ctx, {"seconds": 2})
        self.assertEqual((self.root / "load_rtt.txt").read_text(), "10.5\n11.0\n")
        ts = (self.root / "load_rtt_ts.txt").read_text().splitlines()
        self.assertRegex(ts[0], r"^# start_epoch=\d+(\.\d+)?$")
        self.assertEqual(ts[1:], ["1765540000.100000 1 10.5", "1765540000.145000 3 11.0"])


class TestLabExecutorS3F(unittest.TestCase):
    def setUp(self):
        import tempfile
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name)
        self.runs, self.pops = [], []

        class P:
            def wait(s, timeout=None): return 0
            def terminate(s): pass

        self.ex = runner.LabExecutor(
            repo=self.root, run=lambda a, **k: self.runs.append(a),
            popen=lambda a, **k: self.pops.append(a) or P(), sleep=lambda s: None)
        self.ctx = runner.Context("S3", "lab", "none", 1, self.root, 0, "EMULATED", {})

    def test_tv_dash_and_game_udp_argv_and_outputs(self):
        chunk = json.dumps({"end": {"sum_received": {"bits_per_second": 8e6}}})
        self.ex.start_load(self.ctx, {"kind": "tv_dash", "seconds": 30, "clients": ["tv1", "tv2"],
                                      "chunk_mb": 4, "every_s": 4, "out": "tv_goodput.json"})
        self.ex.start_load(self.ctx, {"kind": "game_udp", "seconds": 30, "client": "game",
                                      "pps": 60, "bytes": 100, "out": "game_rtt.txt"})
        servers = [p for p in self.pops if "iperf3" in p and "-s" in p]
        self.assertEqual([p[-1] for p in servers], ["5211", "5212"])
        tv1 = [p for p in self.pops if p[:4] == ["ip", "netns", "exec", "ll-tv1"]][0]
        self.assertEqual(tv1[4:6], ["bash", "-c"])
        self.assertEqual(tv1[8:], ["30", "10.0.3.2", "5211", "4", "4"])
        self.assertIn('-R -n "$4"M -J', tv1[6])
        game = [p for p in self.pops if p[3] == "ll-game"][0]
        self.assertEqual(game, ["ip", "netns", "exec", "ll-game", "ping", "-n", "-i", "0.0167",
                                "-s", "72", "-w", "30", "10.0.3.2"])
        (self.root / "tv_goodput_tv1.raw").write_text(chunk + chunk)
        (self.root / "tv_goodput_tv2.raw").write_text(chunk)
        (self.root / "game_rtt.txt.raw").write_text("x time=12.5 ms\nx time=13 ms\n")
        self.ex.stop(self.ctx, {})
        self.assertEqual(json.loads((self.root / "tv_goodput.json").read_text()),
                         {"tv1": 8.0, "tv2": 8.0})
        self.assertEqual((self.root / "game_rtt.txt").read_text(), "12.5\n13\n")

    def test_bulk_upload_argv_and_unsupported_move(self):
        self.ex.inject(self.ctx, {"action": "bulk_upload", "seconds": 5, "ns": "ll-cli"})
        up = self.pops[-1]
        self.assertEqual(up[:5], ["ip", "netns", "exec", "ll-cli", "iperf3"])
        self.assertIn("5202", up)
        self.assertEqual(up[up.index("-t") + 1], "5")
        with self.assertRaises(runner.RunnerError):
            self.ex.inject(self.ctx, {"action": "move_bulk_wan2"})

    def test_all_s1_s2_s3_f_steps_supported(self):
        root = Path(__file__).resolve().parent.parent
        for name in ("S1", "S2", "S3", "F"):
            sc = runner.load_scenario(root / "scenarios" / f"{name}.json")
            for st in sc["steps"]:
                if st["op"] == "start_load":
                    self.assertIn(st.get("kind", "iperf3_download"),
                                  runner.LabExecutor.LOAD_KINDS, name)
                elif st["op"] == "inject":
                    self.assertIn(st["action"], runner.LabExecutor.INJECT_ACTIONS, name)
        s5 = runner.load_scenario(root / "scenarios" / "S5.json")
        self.assertTrue(s5.get("star"))


class TestLabExecutorVersions(unittest.TestCase):
    """manifest version_*: tc takes -V, irtt takes `version`, tc is found in /usr/sbin."""

    def setUp(self):
        import os
        import subprocess
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name)
        self.sbin = self.root / "sbin"
        self.sbin.mkdir()
        self.calls = []
        self.os, self.subprocess = os, subprocess

    def tool(self, name):
        f = self.sbin / name
        f.write_text("#!/bin/sh\nexit 0\n")
        f.chmod(0o755)
        return str(f)

    def executor(self, outputs, fail=()):
        sp = self.subprocess

        class R:
            def __init__(s, out, err=""):
                s.stdout, s.stderr = out, err

        def run(argv, **k):
            self.calls.append(argv)
            name = Path(argv[0]).name
            if name in fail:
                raise sp.CalledProcessError(1, argv)
            return R(*outputs.get(name, ("",)))
        return runner.LabExecutor(repo=self.root, run=run)

    def versions(self, ex, path):
        from unittest import mock
        with mock.patch.dict(self.os.environ, {"PATH": path}), \
                mock.patch.object(runner, "EXTRA_PATH", str(self.sbin)):
            return ex.versions()

    def test_tc_and_irtt_use_their_own_version_flags(self):
        for t in ("iperf3", "irtt", "tc"):
            self.tool(t)
        ex = self.executor({"iperf3": ("iperf 3.20 (cJSON 1.7.15)\n",),
                            "irtt": ("irtt version: 0.9.1\n",),
                            "tc": ("tc utility, iproute2-6.14.0, libbpf 1.5.0\n",)})
        v = self.versions(ex, "/nonexistent")
        self.assertEqual(v["tc"], "tc utility, iproute2-6.14.0, libbpf 1.5.0")
        self.assertEqual(v["irtt"], "irtt version: 0.9.1")
        self.assertEqual(v["iperf3"], "iperf 3.20 (cJSON 1.7.15)")
        argv = {Path(a[0]).name: a[1:] for a in self.calls}
        self.assertEqual(argv, {"iperf3": ["--version"], "irtt": ["version"], "tc": ["-V"]})

    def test_tool_in_sbin_is_found_without_sbin_on_path(self):
        exe = self.tool("tc")
        ex = self.executor({"tc": ("tc utility, iproute2-6.1.0\n",)})
        v = self.versions(ex, "/nonexistent")
        self.assertEqual(v["tc"], "tc utility, iproute2-6.1.0")
        self.assertIn([exe, "-V"], self.calls)

    def test_missing_tool_is_not_installed_and_failing_tool_is_unknown(self):
        self.tool("tc")
        self.tool("iperf3")
        ex = self.executor({"iperf3": ("", "iperf 3.9\n")}, fail=("tc",))
        v = self.versions(ex, "/nonexistent")
        self.assertEqual(v["irtt"], "not installed")
        self.assertEqual(v["tc"], "unknown")        # present but the version call failed
        self.assertEqual(v["iperf3"], "iperf 3.9")  # version printed on stderr


class TestRunReliability(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name)
        self.runs, self.terminated = [], []

    def executor(self, rc):
        terminated = self.terminated

        class P:
            def wait(s, timeout=None): return rc
            def terminate(s): terminated.append(1)

        return runner.LabExecutor(repo=self.root, run=lambda a, **k: self.runs.append(a),
                                  popen=lambda a, **k: P(), sleep=lambda s: None)

    def ctx(self, name="S1"):
        return runner.Context(name, "lab", "none", 1, self.root, 0, "EMULATED", {})

    def test_failed_load_generator_fails_stop(self):
        ex = self.executor(rc=1)
        ctx = self.ctx()
        ex.start_load(ctx, {"seconds": 5})
        with self.assertRaises(runner.RunnerError) as cm:
            ex.stop(ctx, {})
        self.assertIn("exited 1", str(cm.exception))

    def test_load_failure_marks_run_failed_and_cleans_router(self):
        ex = self.executor(rc=1)
        sc = {"name": "S1", "steps": [{"op": "start_load", "seconds": 5}, {"op": "stop"}]}
        out = self.root / "run"
        with self.assertRaises(runner.RunnerError):
            runner.run(sc, "lab", "none", 1, out, executor=ex, date="20261212")
        self.assertIn("status=failed", (out / "manifest.txt").read_text())
        self.assertTrue(any(a[1:] == ["clear"] for a in self.runs), self.runs)

    def test_success_does_not_clear_router(self):
        ex = self.executor(rc=0)
        sc = {"name": "S1", "steps": [{"op": "start_load", "seconds": 5}, {"op": "stop"}]}
        runner.run(sc, "lab", "none", 1, self.root / "run", executor=ex, date="20261212")
        self.assertFalse(any(a[1:] == ["clear"] for a in self.runs), self.runs)

    def test_failure_terminates_leftover_loads(self):
        ex = self.executor(rc=0)
        ctx = self.ctx()
        ex.start_load(ctx, {"seconds": 5})
        ctx.failed = True
        ex.cleanup(ctx)
        self.assertEqual(self.terminated, [1])
        self.assertTrue(any(a[1:] == ["clear"] for a in self.runs))

    def test_existing_run_dir_is_never_reused(self):
        out = self.root / "run"
        out.mkdir()
        (out / "download.json").write_text("evidence")     # a crashed run left files, no manifest
        sc = {"name": "S1", "steps": [{"op": "stop"}]}
        with self.assertRaises(runner.RunnerError):
            runner.run(sc, "lab", "none", 1, out, executor=runner.Executor(), date="20261212")
        self.assertEqual((out / "download.json").read_text(), "evidence")


if __name__ == "__main__":
    unittest.main()
