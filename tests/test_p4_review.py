"""Regression tests for the P4 review v1 fixes (FEAT-010). Logs come from the real writers."""
import http.client
import json
import os
import queue
import tempfile
import threading
import unittest
from pathlib import Path

from analysis import anonymise, summarize_matrix as sm
from laglens import daemon
from laglens.act.enforcer import Enforcer
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell
from laglens.ui import replay, server
from scenarios import runner
from tests.test_daemon import Fake, cfg, sample
from tests.test_runner import FakeExecutor, S1


def real_log(tmp, loops=12):
    """A decision log written by the real daemon, with cpu set on every sample."""
    log = DecisionLog(os.path.join(tmp, "d.jsonl"))
    samples = []
    for t in range(loops + 2):
        s = sample(t, 10.0)
        s.cpu_percent = 1.5
        samples.append(s)
    daemon.run(cfg(), collector=Fake(samples), shell=Shell(dry_run=True), log=log,
               sleep=lambda s: None, loops=loops)
    return log


class RealLogReaders(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_tick_carries_the_sample(self):
        log = real_log(self.tmp.name)
        tick = next(e for e in log.tail(500) if e["type"] == "tick")
        self.assertEqual(tick["cpu"], 1.5)
        self.assertIn("wan1", tick["wans"])
        self.assertEqual(set(tick["wans"]["wan1"]), {"rx_mbps", "tx_mbps", "rtt_ms", "loss"})

    def test_replay_reads_the_real_log(self):
        real_log(self.tmp.name)
        v = replay.build_view(replay.load_events(os.path.join(self.tmp.name, "d.jsonl")))
        self.assertEqual([w["name"] for w in v["wans"]], ["wan1"])
        self.assertEqual(v["cpu_percent"], 1.5)
        self.assertGreater(v["wans"][0]["down_kbit"], 0)       # from tick rates

    def test_analysis_cpu_from_the_real_log(self):
        real_log(self.tmp.name)
        events = sm.read_jsonl(Path(self.tmp.name) / "d.jsonl")
        st = sm.stability(events)
        self.assertAlmostEqual(st["cpu_mean"], 1.5)

    def test_estimator_error_reads_rate_events_from_the_real_enforcer(self):
        log = DecisionLog(os.path.join(self.tmp.name, "e.jsonl"))
        enf = Enforcer(cfg(), Shell(dry_run=True), log)
        enf.setup()
        enf.set_rate("wan1", "down", 40000)
        rate_ev = next(e for e in log.tail(50) if e["type"] == "rate")
        t0 = 1000.0
        rate_ev["ts"] = t0 + 32.0
        decisions = [{"type": "start", "ts": t0 + 5.0}, rate_ev]
        events = [{"t": 5.0, "event": "start", "op": "set_arm", "step": {}},
                  {"t": 10.0, "event": "start", "op": "probe", "step": {}},
                  {"t": 30.0, "event": "inject", "op": "inject", "t_start": 30.0, "t_end": 30.1,
                   "truth": "LINE_DOWN", "step": {"action": "step_rate", "rate": "40mbit"}}]
        d = Path(self.tmp.name)
        (d / "load_rtt.txt").write_text("\n".join(["20"] * 3000))
        out = sm.s2_metrics(d, events, decisions, 20.0)
        self.assertAlmostEqual(out["est_err"], abs(40000 - 36000) / 36000 * 100, places=3)
        # the clock anchor is the set_arm start (t=5), so run second 0 is wall 1000
        self.assertEqual(sm.decisions_t0(decisions, events), t0)


class Collect(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "results" / "live").mkdir(parents=True)
        self.calls = []

        class R:
            stdout = "qdisc"

        self.ex = runner.LabExecutor(repo=self.root, run=lambda a, **k: self.calls.append(a) or R())
        self.out = self.root / "run"
        self.out.mkdir()
        steps = [{"op": "idle_probe", "seconds": 10}, {"op": "start_load", "seconds": 50},
                 {"op": "probe", "seconds": 48}]
        self.ctx = runner.Context("S2", "lab", "laglens", 1, self.out, 0, "EMULATED",
                                  {"steps": steps})

    def log(self, rows):
        (self.root / "results" / "live" / "decisions.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows))

    def test_daemon_lives_for_the_whole_scenario(self):
        self.ex.set_arm(self.ctx, {})
        self.assertEqual(self.calls[0][-1], str(10 + 50 + 48 + runner.DAEMON_MARGIN_S))

    def test_collect_copies_only_this_runs_decisions(self):
        self.ex.set_arm(self.ctx, {})
        t0 = self.ex._arm_t0
        self.log([{"ts": t0 - 100, "type": "start"}, {"ts": t0 + 1, "type": "start"},
                  {"ts": t0 + 20, "type": "verdict", "kind": "LINE_DOWN"}])
        self.ex.collect(self.ctx, {})
        rows = [json.loads(l) for l in (self.out / "decisions.jsonl").read_text().splitlines()]
        self.assertEqual([r["type"] for r in rows], ["start", "verdict"])

    def test_collect_fails_if_the_daemon_stopped_early(self):
        self.ex.set_arm(self.ctx, {})
        t0 = self.ex._arm_t0
        self.log([{"ts": t0 + 1, "type": "start"}, {"ts": t0 + 55, "type": "stop"}])
        with self.assertRaises(runner.RunnerError):
            self.ex.collect(self.ctx, {})

    def test_other_arms_collect_no_decisions(self):
        ctx = runner.Context("S2", "lab", "static", 1, self.out, 0, "EMULATED", {"steps": []})
        self.ex.set_arm(ctx, {})
        self.ex.collect(ctx, {})
        self.assertFalse((self.out / "decisions.jsonl").exists())


class RunnerGuards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_existing_run_folder_is_not_overwritten(self):
        out = self.root / "run1"
        runner.run(S1, "lab", "none", 1, out, executor=FakeExecutor())
        before = (out / "manifest.txt").read_text()
        with self.assertRaises(runner.RunnerError):
            runner.run(S1, "lab", "none", 1, out, executor=FakeExecutor())
        self.assertEqual((out / "manifest.txt").read_text(), before)

    def test_sim_run_needs_a_rate_cap_on_every_load(self):
        day = self.root / "day"
        day.mkdir()
        (day / "vm_gate.txt").write_text("gate: PASS\n")
        sc = {"name": "X", "wan": "any", "steps": [{"op": "start_load", "seconds": 5}]}
        with self.assertRaises(runner.RunnerError) as cm:
            runner.run(sc, "home", "none", 1, self.root / "o", executor=FakeExecutor(),
                       day_dir=day, sim="s", wan_iface="usb0", budget=object())
        self.assertIn("bitrate_mbps", str(cm.exception))

    def test_home_static_arm_prints_the_cake_recipe(self):
        said = []
        cfgp = Path(__file__).resolve().parent.parent / "configs" / "lab.json"
        ex = runner.HomeExecutor("192.0.2.10", str(cfgp), prompt=lambda m: "", say=said.append)
        ctx = runner.Context("S1", "home", "static", 1, self.root, 0, "REAL HOME", {"steps": []})
        ex.set_arm(ctx, {})
        text = "\n".join(said)
        self.assertIn("tc qdisc replace dev r1 root cake bandwidth", text)
        self.assertIn("ingress", text)

    def test_budget_abort_tells_the_operator_to_stop_the_load(self):
        said = []
        ex = runner.HomeExecutor("192.0.2.10", say=said.append)
        ex.stop(None, {"op": "stop", "budget_abort": True})
        self.assertTrue(any("STOP the client load" in s for s in said))

    def test_vm_gate_uses_the_last_block(self):
        d = self.root
        (d / "vm_gate.txt").write_text("# vm_gate.sh t1 on h commit a\nFAIL G4: x\ngate: FAIL\n"
                                       "# vm_gate.sh t2 on h commit b\nPASS G1: ok\ngate: PASS\n")
        self.assertTrue(runner.vm_gate_passed(d))
        (d / "vm_gate.txt").write_text("# vm_gate.sh t1 on h commit a\ngate: PASS\n"
                                       "# vm_gate.sh t2 on h commit b\nFAIL G4: x\ngate: FAIL\n")
        self.assertFalse(runner.vm_gate_passed(d))


class Http(unittest.TestCase):
    def start(self, host="127.0.0.1"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = DecisionLog(os.path.join(tmp.name, "d.jsonl"))
        self.intents = queue.Queue()
        self.srv = server.make_server(daemon.State(), self.log, self.intents, host, 0, None,
                                      out=lambda *_: None)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def post(self, headers, body=b'{"action_id": "a1"}'):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=5)
        c.request("POST", "/api/intent/cancel", body=body, headers=headers)
        r = c.getresponse()
        r.read()
        c.close()
        return r.status

    def test_text_plain_post_is_refused(self):
        self.start()
        self.assertEqual(self.post({"Content-Type": "text/plain"}), 415)
        self.assertEqual(self.post({}), 415)
        self.assertTrue(self.intents.empty())

    def test_foreign_origin_is_refused(self):
        self.start()
        port = self.srv.server_address[1]
        js = {"Content-Type": "application/json"}
        self.assertEqual(self.post(dict(js, Origin="http://evil.example")), 403)
        self.assertEqual(self.post(dict(js, Origin="http://localhost:9999")), 403)
        self.assertEqual(self.post(dict(js, Origin=f"http://127.0.0.1:{port}")), 200)
        self.assertEqual(self.post(js), 200)

    def test_json_content_type_with_charset_is_accepted(self):
        self.start()
        self.assertEqual(self.post({"Content-Type": "application/json; charset=utf-8"}), 200)

    def test_rate_limit_is_per_client(self):
        api = server.Api(daemon.State(), None, None, "127.0.0.1", None)
        for _ in range(server.RATE_LIMIT):
            self.assertTrue(api.rate_ok("1.1.1.1"))
        self.assertFalse(api.rate_ok("1.1.1.1"))
        self.assertTrue(api.rate_ok("2.2.2.2"))

    def test_handler_has_a_timeout(self):
        self.assertEqual(server._make_handler(None).timeout, 10)

    def test_replay_on_a_non_loopback_host_gives_a_message(self):
        said = []
        fx = os.path.join(os.path.dirname(__file__), "..", "fixtures", "sample_decisions.jsonl")
        self.assertEqual(replay.run(fx, host="0.0.0.0", port=0, out=said.append), 2)
        self.assertIn("replay failed", said[0])


class ReportAndAnonymiser(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_dir(self, arm, k, status="ok"):
        d = self.root / "emulated" / "S1" / arm / f"run{k}"
        d.mkdir(parents=True)
        (d / "manifest.txt").write_text(f"scenario=S1\nstatus={status}\n")
        return d

    def test_unequal_n_is_flagged(self):
        self.run_dir("none", 1)
        self.run_dir("none", 2)
        self.run_dir("laglens", 1)
        self.run_dir("laglens", 2, status="failed")
        report = sm.build_report(self.root)
        self.assertIn("unequal N", report)
        self.assertIn("none=2, laglens=1", report)

    def test_report_is_not_overwritten_without_force(self):
        self.run_dir("none", 1)
        self.assertEqual(sm.main([str(self.root)]), 0)
        self.assertEqual(sm.main([str(self.root)]), 2)
        self.assertEqual(sm.main([str(self.root), "--force"]), 0)

    def test_anonymiser_scrubs_host_home_and_sim(self):
        src, dst = self.root / "src", self.root / "dst"
        src.mkdir()
        (src / "matrix_manifest.txt").write_text("host=my-laptop\nlog=/Users/alice/x\n")
        (src / "data_usage.csv").write_text("time,sim,run_id,run_mb,cumulative_mb\nt,jio-prepaid,r,1,1\n")
        (src / "manifest.txt").write_text("data_sim=jio-prepaid\n")
        anonymise.anonymise_tree(src, dst)
        blob = "".join(p.read_text() for p in dst.iterdir())
        for secret in ("my-laptop", "alice", "jio"):
            self.assertNotIn(secret, blob)
        self.assertIn("sim-1", blob)


if __name__ == "__main__":
    unittest.main()
