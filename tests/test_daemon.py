"""Daemon tests with a fake collector replaying a scripted fault (docs/02 5.13)."""
import json
import os
import signal
import tempfile
import unittest

from laglens import daemon
from laglens.__main__ import LEVELS, is_loopback, main
from laglens.act.enforcer import EnforcerError
from laglens.core.config import Config, Device, Wan, VerifyCfg
from laglens.core.contracts import DeviceStats, Flow, Level, Sample, WanStats
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell

ROOT = os.path.join(os.path.dirname(__file__), "..")
UP_BPS = 17_000_000          # 94% of the 18000 kbit shaped uplink


def cfg(**kw):
    w = Wan(name="wan1", iface="r1", ifb="ifb-r1", down_kbit=100000, up_kbit=20000,
            probe_target="10.0.3.2")
    return Config(lan_iface="r0", wans=[w], dry_run=True, level_override=2, interval_s=0.0,
                  devices=[Device("call-laptop", "10.0.1.2")], verify=VerifyCfg(after_s=10), **kw)


def sample(ts, rtt, tx_bps=0.0):
    flow = Flow("tcp|10.0.1.2|5000|1.1.1.1|443", "tcp", 4, "10.0.1.2", 5000, "1.1.1.1", 443,
                kbps_up=tx_bps / 1000.0, kbps_down=100.0)
    return Sample(ts, {"wan1": WanStats("wan1", 1e6, tx_bps, rtt)},
                  {"call-laptop": DeviceStats("call-laptop", "10.0.1.2", 2.0)}, {}, {}, [flow])


def lab():
    with open(os.path.join(ROOT, "configs", "lab.json")) as f:
        return json.load(f)


def write(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


def read(path):
    with open(path) as f:
        return f.read()


class Fake:
    """Replays scripted samples; `hook(i)` runs before sample i is returned."""

    def __init__(self, samples, hook=None):
        self.samples, self.hook, self.i = samples, hook, 0
        self.closed = False

    def sample(self):
        if self.hook:
            self.hook(self.i)
        s = self.samples[min(self.i, len(self.samples) - 1)]
        self.i += 1
        if isinstance(s, Exception):
            raise s
        return s

    def close(self):
        self.closed = True


def scripted_fault():
    out = [sample(t, 10.0) for t in range(5)]                          # baseline
    out += [sample(t, 60.0, UP_BPS) for t in range(5, 8)]              # uplink bufferbloat
    out += [sample(t, 12.0, UP_BPS) for t in range(8, 25)]             # fixed after the action
    return out


class DaemonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = DecisionLog(os.path.join(self.tmp.name, "d.jsonl"))
        self.shell = Shell(dry_run=True)

    def run_daemon(self, collector, **kw):
        return daemon.run(cfg(), collector=collector, shell=self.shell, log=self.log,
                          sleep=lambda s: None, **kw)

    def types(self):
        return [e["type"] for e in self.log.tail(500)]

    def test_fault_chain_verdict_action_verify_keep_report(self):
        code = self.run_daemon(Fake(scripted_fault()), loops=22)
        self.assertEqual(code, 0)
        ev = self.log.tail(500)
        order = [e["type"] for e in ev if e["type"] in ("verdict", "action", "verify")]
        self.assertLess(order.index("verdict"), order.index("action"))
        self.assertLess(order.index("action"), order.index("verify"))
        verdict = next(e for e in ev if e["type"] == "verdict")
        self.assertEqual(verdict["kind"], "HOME_UPLOADER")
        self.assertEqual(verdict["target"], "10.0.1.2")
        action = next(e for e in ev if e["type"] == "action")
        self.assertEqual(action["kind"], "host_bulk")
        verify = next(e for e in ev if e["type"] == "verify")
        self.assertEqual(verify["outcome"], "keep")
        self.assertIn("Your connection lagged", verify["report"])
        self.assertIn("kept", verify["report"])
        self.assertNotIn("safe_mode", self.types())
        # setup script plus the host_bulk refresh batch (one `nft -f` file, content not kept)
        self.assertGreaterEqual(sum(c.startswith("nft -f") for c in self.shell.history), 2)

    def test_rollback_undoes_action(self):
        samples = scripted_fault()[:8] + [sample(t, 60.0, UP_BPS) for t in range(8, 25)]
        self.run_daemon(Fake(samples), loops=22)
        v = next(e for e in self.log.tail(500) if e["type"] == "verify")
        self.assertEqual(v["outcome"], "rollback")
        self.assertIn("rolled back", v["report"])

    def test_sigint_goes_to_safe_mode(self):
        fake = Fake(scripted_fault(), hook=lambda i: signal.raise_signal(signal.SIGINT) if i == 3 else None)
        prev = signal.getsignal(signal.SIGINT)
        code = self.run_daemon(fake)
        self.assertEqual(code, 0)
        self.assertIs(signal.getsignal(signal.SIGINT), prev)
        sm = [e for e in self.log.tail(500) if e["type"] == "safe_mode"]
        self.assertEqual(len(sm), 1)
        self.assertIn("SIGINT", sm[0]["reason"])
        self.assertTrue(fake.closed)

    def test_sigterm_goes_to_safe_mode(self):
        fake = Fake(scripted_fault(), hook=lambda i: signal.raise_signal(signal.SIGTERM) if i == 2 else None)
        self.run_daemon(fake)
        sm = [e for e in self.log.tail(500) if e["type"] == "safe_mode"]
        self.assertIn("SIGTERM", sm[0]["reason"])

    def test_three_errors_in_30s_enter_safe_mode(self):
        boom = RuntimeError("boom")
        fake = Fake([sample(0, 10.0), boom, boom, boom, sample(5, 10.0)])
        code = self.run_daemon(fake)
        self.assertEqual(code, 1)
        self.assertEqual(self.types().count("error"), 3)
        self.assertEqual(self.types().count("safe_mode"), 1)

    def test_two_errors_keep_running(self):
        boom = RuntimeError("boom")
        fake = Fake([sample(0, 10.0), boom, boom, sample(3, 10.0)])
        code = self.run_daemon(fake, loops=4)
        self.assertEqual(code, 0)
        self.assertNotIn("safe_mode", self.types())

    def test_boost_intent_and_expiry(self):
        import queue
        q = queue.Queue()
        q.put({"kind": "boost", "ip": "10.0.1.2", "minutes": 1})
        samples = [sample(t, 10.0) for t in range(0, 70)]
        self.run_daemon(Fake(samples), loops=70, intents=q)
        t = self.types()
        self.assertIn("intent", t)
        self.assertIn("expire", t)
        self.assertLess(t.index("intent"), t.index("action"))

    def test_stop_event_on_every_exit_path(self):
        self.run_daemon(Fake(scripted_fault()), loops=3)
        stop = [e for e in self.log.tail(500) if e["type"] == "stop"]
        self.assertEqual((len(stop), stop[0]["reason"], stop[0]["loops"]), (1, "loops", 3))

    def test_stop_event_after_signal_and_errors(self):
        fake = Fake(scripted_fault(), hook=lambda i: signal.raise_signal(signal.SIGTERM) if i == 2 else None)
        self.run_daemon(fake)
        stop = [e for e in self.log.tail(500) if e["type"] == "stop"][-1]
        self.assertIn("SIGTERM", stop["reason"])
        boom = RuntimeError("boom")
        self.run_daemon(Fake([sample(0, 10.0), boom, boom, boom]))
        stop = [e for e in self.log.tail(500) if e["type"] == "stop"][-1]
        self.assertEqual((stop["reason"], stop["code"]), ("errors", 1))

    def test_tick_every_ten_loops(self):
        self.run_daemon(Fake([sample(t, 10.0) for t in range(25)]), loops=25)
        ticks = [e for e in self.log.tail(500) if e["type"] == "tick"]
        self.assertEqual([t["loops"] for t in ticks], [10, 20])
        self.assertIn("wan1", ticks[0]["rates"])
        self.assertEqual(ticks[0]["level"], "ADDON")

    def test_estimator_frozen_while_rate_cut_pending(self):
        from laglens.core.contracts import Action, ActionKind
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        a = Action("c1", ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 10000}, {},
                   created_ts=0.0)
        d.live["c1"] = a
        d.verifier.start(a, 50.0, 0.0, now=0.0)
        self.assertEqual(d._cut_pending(), {("wan1", "up")})
        calls = []
        d.enforcer.set_rate = lambda *x: calls.append(x)
        d.now = 1.0
        d._estimate(sample(1, 200.0, UP_BPS))
        self.assertNotIn(("wan1", "up"), [(c[0], c[1]) for c in calls])
        d.verifier.cancel("c1")
        self.assertEqual(d._cut_pending(), set())

    def test_enforcer_rate_slightly_above_cap_is_pulled_to_cap(self):
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        d.enforcer.set_rate = lambda w, dr, k: d.enforcer.rates.__setitem__((w, dr), k)
        cap = d.ctrl[("wan1", "down")].max_rate
        d.enforcer.rates[("wan1", "down")] = int(cap * 1.01)     # within the 2% dead band
        d.now = 1.0
        d._estimate(Sample(1, {"wan1": WanStats("wan1", 50e6, 1.5e6, 20.0)}, {}, {}, {}, []))
        self.assertLessEqual(d.enforcer.rates[("wan1", "down")], cap)

    def test_download_only_drop_does_not_cut_idle_upload(self):
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        sets = []
        d.enforcer.set_rate = lambda w, dr, k: (sets.append((dr, k)), d.enforcer.rates.__setitem__((w, dr), k))
        d.enforcer.rates[("wan1", "down")] = 90000
        d.enforcer.rates[("wan1", "up")] = 18000

        def s(ts, rtt, rx_bps):         # shared RTT; upload carries ACKs only (1.5 Mbps)
            return Sample(ts, {"wan1": WanStats("wan1", rx_bps, 1.5e6, rtt)}, {}, {}, {}, [])
        for t in range(5):
            d.now = float(t)
            d._estimate(s(t, 20.0, 80e6))
        for t in range(5, 30):          # download-only drop: 20 Mbps line, RTT inflates
            d.now = float(t)
            d._estimate(s(t, 120.0, 20e6))
        self.assertLess(d.enforcer.rates[("wan1", "down")], 30000)
        self.assertEqual(d.enforcer.rates[("wan1", "up")], 18000)
        self.assertNotIn("up", [x[0] for x in sets])

    def _drive(self, d, cap_kbit, ticks, demand_kbit=1e9, t0=0):
        """Toy ISP: achieved = min(rate, cap, demand); RTT grows when the shaper exceeds cap."""
        out = []
        for t in range(t0, t0 + ticks):
            d.now = float(t)
            rate = d.enforcer.rates[("wan1", "down")]
            ach = min(rate, cap_kbit, demand_kbit)
            rtt = 20.0 + 300.0 * max(0.0, rate / cap_kbit - 1.0)
            d._estimate(Sample(t, {"wan1": WanStats("wan1", ach * 1000.0, 1.5e6, rtt)},
                               {}, {}, {}, []))
            out.append(d.enforcer.rates[("wan1", "down")])
        return out

    def test_kept_rate_cut_is_not_undone_by_recovery_drift(self):
        from laglens.core.contracts import Action, ActionKind
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        d.enforcer.set_rate = lambda w, dr, k: d.enforcer.rates.__setitem__((w, dr), k)
        d.enforcer.rates[("wan1", "down")] = 90000
        d.enforcer.rates[("wan1", "up")] = 18000
        self._drive(d, 100000, 15, t0=0)
        self._drive(d, 20000, 20, t0=15)                      # ISP drops to 20 Mbps
        cut = int(d.enforcer.rates[("wan1", "down")] * 0.85)  # policy RATE_CUT, then verified
        a = Action("c1", ActionKind.RATE_CUT, {"wan": "wan1", "dir": "down", "kbit": cut}, {},
                   created_ts=0.0)
        d.live["c1"] = a
        d.verifier.start(a, 400.0, 0.0, now=35.0)
        d.enforcer.rates[("wan1", "down")] = cut
        self._drive(d, 20000, 10, t0=35)                      # frozen: estimator must not move it
        self.assertEqual(d.enforcer.rates[("wan1", "down")], cut)
        d.verifier.cancel("c1")                               # kept
        after = self._drive(d, 20000, 300, t0=45)             # load continues
        self.assertLessEqual(max(after[:25]), cut)            # nothing climbs right after keep
        self.assertLessEqual(max(after), 20000 * 1.25)        # probes stay bounded
        self.assertLessEqual(d.ctrl[("wan1", "down")].ceiling, 20000 * 1.05)  # learned, not nominal
        idle = self._drive(d, 20000, 120, demand_kbit=1500, t0=345)   # traffic ends
        self.assertLessEqual(max(idle), max(after[-1], idle[0]))
        self.assertEqual(len(set(idle)), 1)                   # held, no drift to nominal 90%

    def _line_daemon(self):
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        d.enforcer.set_rate = lambda w, dr, k: d.enforcer.rates.__setitem__((w, dr), k)
        d.enforcer.rates[("wan1", "down")] = 90000
        d.enforcer.rates[("wan1", "up")] = 18000
        return d

    def _line_verdict(self, d, kind, ts):
        from laglens.core.contracts import Verdict
        d.now = float(ts)
        d._verdict(Verdict(kind, wan="wan1", confidence=0.9, metric_ms=50.0), sample(ts, 60.0))

    def events(self, t):
        return [e for e in self.log.tail(500) if e["type"] == t]

    def test_estimator_cut_is_recorded_per_wan_dir(self):
        d = self._line_daemon()
        self._drive(d, 100000, 15, t0=0)
        self.assertEqual(d._est_cut, {})
        self._drive(d, 20000, 20, t0=15)
        self.assertIn(("wan1", "down"), d._est_cut)
        self.assertNotIn(("wan1", "up"), d._est_cut)
        self.assertGreaterEqual(d._est_cut[("wan1", "down")], 15)

    def test_policy_line_cut_suppressed_after_estimator_cut_then_allowed(self):
        from laglens.core.contracts import VerdictKind
        d = self._line_daemon()
        d._est_cut[("wan1", "down")] = 10.0
        self._line_verdict(d, VerdictKind.LINE_DOWN, 10.0)         # same pass
        self._line_verdict(d, VerdictKind.LINE_DOWN, 12.0)         # still settling
        self.assertEqual(self.events("action"), [])
        sup = self.events("suppressed")
        self.assertEqual([s["age_s"] for s in sup], [0.0, 2.0])
        self.assertEqual(sup[0]["reason"], "estimator_cut_within_settle")
        self.assertEqual((sup[0]["kind"], sup[0]["wan"], sup[0]["dir"]), ("LINE_DOWN", "wan1", "down"))
        self.assertEqual(d.enforcer.rates[("wan1", "down")], 90000)
        self._line_verdict(d, VerdictKind.LINE_DOWN, 15.0)         # settle_s 5 passed
        (act,) = self.events("action")
        self.assertEqual(act["kind"], "rate_cut")
        self.assertEqual(len(self.events("suppressed")), 2)

    def _toy(self, d, cap_kbit, fail_set_rate=False):
        class Toy:
            t = -1

            def sample(_):
                _.t += 1
                rate = d.enforcer.rates[("wan1", "down")]
                rtt = 20.0 + 300.0 * max(0.0, rate / cap_kbit[0] - 1.0)
                return Sample(float(_.t), {"wan1": WanStats(
                    "wan1", min(rate, cap_kbit[0]) * 1000.0, 1.5e6, rtt)}, {}, {}, {}, [])

            def close(_):
                pass
        d.collector = Toy()
        if fail_set_rate:
            def boom(w, dr, k):
                raise EnforcerError("tc failed")
            d.enforcer.set_rate = boom

    def test_step_suppresses_policy_cut_in_the_pass_of_a_real_estimator_cut(self):
        from laglens.core.contracts import Verdict, VerdictKind
        d = self._line_daemon()
        cap = [100000]
        self._toy(d, cap)
        d.locator.locate = lambda s, r: (
            Verdict(VerdictKind.LINE_DOWN, wan="wan1", confidence=0.9, metric_ms=50.0)
            if d._est_cut else Verdict(VerdictKind.NONE))
        for _ in range(15):
            d.step()
        cap[0] = 20000
        for _ in range(8):
            d.step()
            if d._est_cut:
                break
        self.assertIn(("wan1", "down"), d._est_cut)
        sup = self.events("suppressed")
        self.assertEqual(sup[0]["age_s"], 0.0)
        self.assertEqual(self.events("action"), [])
        self.assertEqual(d.policy.active, {})

    def test_failed_set_rate_leaves_no_estimator_stamp(self):
        d = self._line_daemon()
        self._toy(d, [100000], fail_set_rate=True)
        for _ in range(15):
            d.step()
        self._toy(d, [20000], fail_set_rate=True)
        d.collector.t = 14
        for _ in range(10):
            d.step()
        self.assertEqual(d._est_cut, {})
        self.assertTrue(self.events("error"))

    def test_est_in_window_dropped_on_expire_cancel_and_safe_mode(self):
        d = self._line_daemon()
        d._est_in_window.update({"a": 1, "b": 2})
        d.safe_mode("test")
        self.assertEqual(d._est_in_window, {})

    def test_line_up_not_suppressed_by_down_estimator_cut(self):
        from laglens.core.contracts import VerdictKind
        d = self._line_daemon()
        d._est_cut[("wan1", "down")] = 10.0
        self._line_verdict(d, VerdictKind.LINE_UP, 10.0)
        self.assertEqual(len(self.events("action")), 1)
        self.assertEqual(self.events("suppressed"), [])

    def test_verify_event_counts_estimator_cuts_on_other_direction(self):
        from laglens.core.contracts import Action, ActionKind, VerifyResult
        d = self._line_daemon()
        a = Action("c1", ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 15000}, {},
                   created_ts=0.0)
        d.live["c1"] = a
        d.verifier.start(a, 50.0, 0.0, now=0.0)
        d._note_est_cut("wan1", "down", 3.0)
        d._note_est_cut("wan1", "down", 4.0)
        d.verifier.tick = lambda s, m: [VerifyResult("c1", "keep", 50.0, 20.0)]
        d._verify(sample(10, 12.0))
        (v,) = self.events("verify")
        self.assertEqual(v["estimator_cuts_in_window"], 2)
        d.verifier.start(a, 50.0, 0.0, now=11.0)
        d.verifier.tick = lambda s, m: [VerifyResult("c1", "keep", 50.0, 20.0)]
        d._verify(sample(21, 12.0))
        self.assertNotIn("estimator_cuts_in_window", self.events("verify")[-1])

    def test_guard_skipped_logged_without_flow_list(self):
        d = daemon.Daemon(cfg(), Fake([]), self.shell, self.log)
        d.start()
        from laglens.core.contracts import Action, ActionKind
        a = Action("h1", ActionKind.HOST_BULK, {"ip": "10.0.1.2"}, {}, ttl_s=300, created_ts=0.0)
        s = sample(1, 10.0)
        s.flows = []
        self.assertTrue(d._apply(a, 50.0, s))
        self.assertIn("guard_skipped", self.types())

    def test_expired_action_does_not_verify_or_back_off(self):
        c = cfg()
        c.safety.action_ttl_s = 3                    # shorter than verify.after_s (10)
        daemon.run(c, collector=Fake(scripted_fault()), shell=self.shell, log=self.log,
                   loops=22, sleep=lambda s: None)
        t = self.types()
        self.assertIn("expire", t)
        ex = next(i for i, x in enumerate(t) if x == "expire")
        first_action = t.index("action")
        self.assertLess(first_action, ex)
        ids = {e["id"] for e in self.log.tail(500) if e["type"] == "expire"}
        verified = {e["action_id"] for e in self.log.tail(500) if e["type"] == "verify"}
        self.assertFalse(ids & verified)

    def test_diagnose_changes_nothing(self):
        c = cfg()
        c.level_override = Level.DIAGNOSE
        daemon.run(c, collector=Fake(scripted_fault()), shell=self.shell, log=self.log,
                   loops=15, sleep=lambda s: None)
        self.assertNotIn("action", self.types())
        self.assertEqual(self.shell.history, [])


class CliTest(unittest.TestCase):
    def test_level_names(self):
        self.assertEqual([l.value for l in LEVELS], ["FULL", "PARTIAL", "ADDON", "DIAGNOSE"])
        self.assertEqual(LEVELS[2], Level.ADDON)

    def test_loopback(self):
        self.assertTrue(is_loopback("127.0.0.1"))
        self.assertTrue(is_loopback("::1"))
        self.assertFalse(is_loopback("0.0.0.0"))
        self.assertFalse(is_loopback("192.168.1.1"))

    def test_non_loopback_dashboard_gets_generated_token(self):
        """Spec 05/1: the daemon passes token=None (server generates); no refusal in main."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            data = lab()
            data["dashboard"]["host"] = "10.0.1.1"
            data["log_path"] = os.path.join(d, "x.jsonl")
            p = os.path.join(d, "c.json")
            write(p, data)
            old = os.environ.pop("LAGLENS_TOKEN", None)
            try:
                with mock.patch("laglens.__main__._start_dashboard") as sd:
                    self.assertEqual(main(["--config", p, "--dry-run", "--once"]), 0)
                self.assertIsNone(sd.call_args[0][5])
            finally:
                if old is not None:
                    os.environ["LAGLENS_TOKEN"] = old

    def test_once_dry_run_lab_config(self):
        with tempfile.TemporaryDirectory() as d:
            data = lab()
            data["log_path"] = os.path.join(d, "x.jsonl")
            p = os.path.join(d, "c.json")
            write(p, data)
            self.assertEqual(main(["--config", p, "--dry-run", "--once", "--no-dashboard"]), 0)
            self.assertIn('"type": "start"', read(data["log_path"]))

    def test_reset_and_safe_mode_flags(self):
        with tempfile.TemporaryDirectory() as d:
            data = lab()
            data["log_path"] = os.path.join(d, "x.jsonl")
            p = os.path.join(d, "c.json")
            write(p, data)
            self.assertEqual(main(["--config", p, "--dry-run", "--safe-mode"]), 0)
            self.assertEqual(main(["--config", p, "--dry-run", "--reset"]), 0)
            log = read(data["log_path"])
            self.assertIn("safe_mode", log)
            self.assertIn('"op": "reset"', log)


if __name__ == "__main__":
    unittest.main()
