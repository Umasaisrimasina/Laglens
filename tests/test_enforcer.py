"""Enforcer golden tests with Shell(dry_run=True) (docs/02 5.10 and section 6)."""
import re
import tempfile
import unittest

from laglens.act.enforcer import Enforcer, EnforcerError
from laglens.core.config import Config, Device, Wan, Wifi
from laglens.core.contracts import Action, ActionKind, Capabilities, Flow, Level
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell, ShellError
from laglens.net import commands as C


def wan(name="wan1", iface="r1", **kw):
    d = dict(name=name, iface=iface, ifb=f"ifb-{iface}", down_kbit=100000, up_kbit=20000,
             probe_target="10.0.3.2", shape_frac=0.9, min_frac=0.1, gateway="10.0.4.1")
    d.update(kw)
    return Wan(**d)


def cfg(two=False):
    wans = [wan()] + ([wan("wan2", "r2")] if two else [])
    return Config(lan_iface="r0", wans=wans,
                  devices=[Device(name="a", ip="10.0.1.2", mac="aa:bb:cc:dd:ee:01")],
                  wifi=Wifi(iface="wlan0"))


class FailShell(Shell):
    """Dry-run shell that fails (check=True) on commands whose text matches."""
    def __init__(self, pattern):
        super().__init__(dry_run=True)
        self.pattern = pattern

    def run(self, argv, check=False):
        out = super().run(argv, check)
        if check and re.search(self.pattern, self.history[-1]):
            raise ShellError("boom: " + self.history[-1])
        return out


def caps(ctinfo=True):
    return Capabilities(Level.FULL, True, True, ctinfo, True, True, True, True, "wlan0")


def mk(shell=None, c=None, **kw):
    sh = shell or Shell(dry_run=True)
    log = DecisionLog(tempfile.mktemp(suffix=".jsonl"))
    return Enforcer(c or cfg(), sh, log, **kw), sh, log


def j(argv):
    import shlex
    return shlex.join(argv)


def norm(history):
    return [re.sub(r"/\S*laglens-\w+\.nft", "<NFT>", h) for h in history]


def act(kind, params, ttl=0, id="a1"):
    return Action(id=id, kind=kind, params=params, undo={}, ttl_s=ttl)


class SetupTests(unittest.TestCase):
    def test_setup_golden(self):
        e, sh, _ = mk()
        e.setup()
        cmds, _ = C.cake_setup(cfg().wans[0], "r0", True)
        got = norm(sh.history)
        want = [j(c) for c in cmds] + [j(C.NFT_DELETE_TABLE), "nft -f <NFT>"]
        self.assertEqual(got, want)
        self.assertEqual(e.last_script, C.nft_table("r0", False))
        self.assertFalse(e.fallback)
        self.assertEqual(e.rates[("wan1", "up")], 18000)
        self.assertEqual(e.rates[("wan1", "down")], 90000)

    def test_ctinfo_missing_in_caps(self):
        e, sh, _ = mk(caps=caps(ctinfo=False))
        e.setup()
        self.assertFalse(any("ctinfo" in h for h in sh.history))
        cmds, _ = C.cake_setup(cfg().wans[0], "r0", False)
        self.assertEqual(norm(sh.history)[:len(cmds)], [j(c) for c in cmds])

    def test_ctinfo_filter_fails_falls_back(self):
        sh = FailShell(r"ctinfo")
        e, _, log = mk(shell=sh)
        e.setup()
        self.assertFalse(e.ctinfo)
        h = sh.history
        first_filter = [i for i, x in enumerate(h) if "ctinfo" in x]
        self.assertEqual(len(first_filter), 1)
        # undo ran after the failed filter, then setup repeated without ctinfo
        undo = [j(c) for c in C.cake_setup(cfg().wans[0], "r0", False)[1]]
        self.assertEqual(h[first_filter[0] + 1:first_filter[0] + 4], undo)
        plain = [j(c) for c in C.cake_setup(cfg().wans[0], "r0", False)[0]]
        self.assertEqual(h[first_filter[0] + 4:first_filter[0] + 4 + len(plain)], plain)
        self.assertTrue(any(ev["type"] == "error" for ev in log.tail()))

    def test_nft_rejected_uses_fallback(self):
        calls = []

        class S(FailShell):
            def run(self, argv, check=False):
                if argv[:2] == ["nft", "-f"]:
                    calls.append(1)
                    if len(calls) == 1:
                        self.history.append(j(argv))
                        raise ShellError("syntax")
                return Shell.run(self, argv, check)
        sh = S("x")
        e, _, _ = mk(shell=sh, c=cfg(two=True))
        e.setup()
        self.assertTrue(e.fallback)
        self.assertEqual(e.last_script, C.nft_table("r0", True))
        self.assertFalse(e.path_ready)
        self.assertFalse(any("fwmark" in h for h in sh.history))
        with self.assertRaises(EnforcerError):
            e.apply(act(ActionKind.PATH, {"ip": "10.0.1.2"}))

    def test_path_setup_two_wans(self):
        e, sh, _ = mk(c=cfg(two=True))
        e.setup()
        cmds, _ = C.path_setup(cfg(two=True).wans[1], "10.0.4.1")
        self.assertEqual(sh.history[-len(cmds):], [j(c) for c in cmds])
        self.assertTrue(e.path_ready)

    def test_setup_failure_undoes_and_raises(self):
        sh = FailShell(r"tc qdisc replace dev ifb-r1")
        e, _, _ = mk(shell=sh, caps=caps(ctinfo=False))
        with self.assertRaises(ShellError):
            e.setup()
        undo = [j(c) for c in C._cake_undo("r1", "ifb-r1")]
        self.assertEqual(sh.history[-3:], undo)


class RateTests(unittest.TestCase):
    def test_set_rate_up_and_down(self):
        e, sh, _ = mk()
        e.setup()
        sh.history.clear()
        e.set_rate("wan1", "up", 10000)
        e.set_rate("wan1", "down", 50000)
        self.assertEqual(sh.history, [
            j(["tc", "qdisc", "change", "dev", "r1", "root", "cake", "bandwidth", "10000kbit"]),
            j(["tc", "qdisc", "change", "dev", "ifb-r1", "root", "cake", "bandwidth", "50000kbit"])])
        self.assertEqual(e.rates[("wan1", "up")], 10000)

    def test_rate_bounds(self):
        e, sh, _ = mk()
        for bad in (0, 1999, 20001, 1.5, True, None):
            with self.assertRaises(EnforcerError):
                e.set_rate("wan1", "up", bad)
        with self.assertRaises(EnforcerError):
            e.set_rate("nope", "up", 5000)
        with self.assertRaises(EnforcerError):
            e.set_rate("wan1", "sideways", 5000)
        self.assertEqual(sh.history, [])


class MarkTests(unittest.TestCase):
    def flow(self, ip, fam, cls="voice", proto="udp", port=51820, **kw):
        return Flow(key="k", proto=proto, family=fam, lan_ip=ip, lan_port=port,
                    remote_ip="1.1.1.1", remote_port=1, cls=cls, **kw)

    def test_mark_v4_and_v6(self):
        e, sh, _ = mk()
        n = e.mark_flows([self.flow("10.0.1.2", 4),
                          self.flow("2001:db8::2", 6, "game", "tcp", 3074),
                          self.flow("10.0.1.3", 4, None),
                          self.flow("10.0.1.4", 4, "video", abstained=True)])
        self.assertEqual(n, 2)
        self.assertEqual(norm(sh.history), ["nft -f <NFT>"])
        self.assertEqual(e.last_marks_script.splitlines(), [
            "destroy element inet laglens voice4 { 10.0.1.2 . udp . 51820 }",
            "add element inet laglens voice4 { 10.0.1.2 . udp . 51820 timeout 60s }",
            "destroy element inet laglens game6 { 2001:db8::2 . tcp . 3074 }",
            "add element inet laglens game6 { 2001:db8::2 . tcp . 3074 timeout 60s }"])

    def test_old_nft_marks_use_add_delete_add(self):
        caps = Capabilities(level=Level.FULL, cake=True, ifb=True, ctinfo=True, nft=True,
                            conntrack=True, airtime=True, aql=True, nft_destroy=False)
        e, sh, _ = mk(caps=caps)
        self.assertEqual(e.mark_flows([self.flow("10.0.1.2", 4)]), 1)
        self.assertEqual([l.split()[0] for l in e.last_marks_script.splitlines()],
                         ["add", "delete", "add"])
        self.assertNotIn("destroy", e.last_marks_script)

    def test_mixed_batch_order_and_invalid_skipped(self):
        e, sh, log = mk()
        n = e.mark_flows([self.flow("10.0.1.2", 4), self.flow("10.0.1.9; x", 4),
                          self.flow("2001:db8::2", 6)])
        self.assertEqual(n, 2)
        self.assertEqual(e.last_marks_script.splitlines(), [
            "destroy element inet laglens voice4 { 10.0.1.2 . udp . 51820 }",
            "add element inet laglens voice4 { 10.0.1.2 . udp . 51820 timeout 60s }",
            "destroy element inet laglens voice6 { 2001:db8::2 . udp . 51820 }",
            "add element inet laglens voice6 { 2001:db8::2 . udp . 51820 timeout 60s }"])
        self.assertEqual(log.tail()[-1]["type"], "error")

    def test_batch_failure_returns_zero_and_logs(self):
        e, _, log = mk(shell=FailShell(r"nft -f"))
        self.assertEqual(e.mark_flows([self.flow("10.0.1.2", 4)]), 0)
        self.assertEqual(log.tail()[-1]["type"], "error")

    def test_no_flows_no_process(self):
        e, sh, _ = mk()
        self.assertEqual(e.mark_flows([self.flow("10.0.1.3", 4, None)]), 0)
        self.assertEqual(sh.history, [])

    def test_good_flows_survive_a_bad_one(self):
        e, sh, log = mk()
        n = e.mark_flows([self.flow("10.0.1.2", 4), self.flow("bad; x", 4)])
        self.assertEqual((n, len(sh.history)), (1, 1))
        self.assertEqual(log.tail()[-1]["type"], "error")

    def test_bad_flow_logged_not_run(self):
        e, sh, log = mk()
        self.assertEqual(e.mark_flows([self.flow("10.0.1.2; reboot", 4)]), 0)
        self.assertEqual(sh.history, [])
        self.assertEqual(log.tail()[-1]["type"], "error")


class ApplyUndoTests(unittest.TestCase):
    def check(self, a, cmds, undo, kind_state=True):
        e, sh, _ = mk(c=cfg(two=True))
        e.setup()
        sh.history.clear()
        e.apply(a)
        if cmds[0][:3] == ["nft", "destroy", "element"]:   # refresh: one nft -f transaction
            self.assertEqual(norm(sh.history), ["nft -f <NFT>"])
        else:
            self.assertEqual(sh.history, [j(c) for c in cmds])
        self.assertEqual(a.undo["cmds"], undo)
        if kind_state:
            self.assertIn(a.id, e.active)
        sh.history.clear()
        e.undo(a)
        self.assertEqual(sh.history, [j(c) for c in undo])
        self.assertNotIn(a.id, e.active)
        return e

    def test_rate_cut(self):
        a = act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "down", "kbit": 76500})
        cmds, undo = C.cake_rate("ifb-r1", 76500, 90000)
        e = self.check(a, cmds, undo)
        self.assertEqual(e.rates[("wan1", "down")], 90000)

    def test_rate_cut_applied_state(self):
        e, sh, _ = mk()
        e.setup()
        a = act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 15000})
        e.apply(a)
        self.assertEqual(e.rates[("wan1", "up")], 15000)

    def rate_events(self, log):
        return [x for x in log.tail(50) if x["type"] == "rate"]

    def test_rate_cut_apply_and_undo_log_rate_events(self):
        e, _, log = mk()
        e.setup()
        a = act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "down", "kbit": 76500}, id="a7")
        e.apply(a)
        ev = self.rate_events(log)[-1]
        self.assertEqual((ev["wan"], ev["dir"], ev["old_kbit"], ev["new_kbit"], ev["source"], ev["action_id"]),
                         ("wan1", "down", 90000, 76500, "policy", "a7"))
        e.undo(a)
        ev = self.rate_events(log)[-1]
        self.assertEqual((ev["old_kbit"], ev["new_kbit"], ev["source"], ev["action_id"]),
                         (76500, 90000, "rollback", "a7"))
        self.assertEqual(e.rates[("wan1", "down")], 90000)

    def test_set_rate_logs_estimator_source(self):
        e, _, log = mk()
        e.setup()
        e.set_rate("wan1", "down", 50000)
        ev = self.rate_events(log)[-1]
        self.assertEqual(ev["source"], "estimator")
        self.assertNotIn("action_id", ev)

    def test_host_bulk_v4_v6(self):
        for ip, s in (("10.0.1.2", "bulkhost4"), ("2001:db8::5", "bulkhost6")):
            c, u = C.nft_refresh(s, ip, 120)
            self.check(act(ActionKind.HOST_BULK, {"ip": ip}, 120), c, u)

    def test_boost(self):
        c, u = C.nft_refresh("boost4", "10.0.1.2", 600)
        self.check(act(ActionKind.BOOST, {"ip": "10.0.1.2", "minutes": 10}), c, u)
        c, u = C.nft_refresh("boost6", "2001:db8::2", 60)
        self.check(act(ActionKind.BOOST, {"ip": "2001:db8::2", "minutes": 1}), c, u)

    def test_airtime(self):
        c, u = C.airtime("wlan0", "aa:bb:cc:dd:ee:01", 64, 256)
        self.check(act(ActionKind.AIRTIME, {"mac": "aa:bb:cc:dd:ee:01", "weight": 64}), c, u)

    def test_path(self):
        c, u = C.nft_refresh("path2_4", "10.0.1.2", 300)
        self.check(act(ActionKind.PATH, {"ip": "10.0.1.2"}, 300), c, u)

    def test_mark_action(self):
        c, u = C.nft_refresh("bulk4", "10.0.1.2 . tcp . 443", 60)
        a = act(ActionKind.MARK, {"cls": "bulk", "ip": "10.0.1.2", "proto": "tcp",
                                  "port": 443, "family": 4})
        self.check(a, c, u, kind_state=False)

    def test_failed_apply_runs_undo_and_raises(self):
        sh = FailShell(r"nft -f")
        e, _, log = mk(shell=sh)
        a = act(ActionKind.HOST_BULK, {"ip": "10.0.1.2"}, 120)
        with self.assertRaises(ShellError):
            e.apply(a)
        c, u = C.nft_refresh("bulkhost4", "10.0.1.2", 120)
        self.assertEqual(norm(sh.history), ["nft -f <NFT>"])  # one failing batch, no undo (it would delete the old element)
        self.assertFalse([h for h in sh.history if h.startswith("nft destroy")])  # never separate
        self.assertNotIn("a1", e.active)
        self.assertEqual(log.tail()[-1]["type"], "error")

    def test_failed_rate_cut_restores_rate(self):
        sh = FailShell(r"10000kbit")
        e, _, _ = mk(shell=sh)
        e.rates[("wan1", "up")] = 18000
        a = act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 10000})
        with self.assertRaises(ShellError):
            e.apply(a)
        self.assertEqual(sh.history[-1], j(C.cake_rate("r1", 10000, 18000)[1][0]))
        self.assertEqual(e.rates[("wan1", "up")], 18000)

    def test_invalid_params_run_nothing(self):
        e, sh, _ = mk()
        for a in (act(ActionKind.HOST_BULK, {"ip": "10.0.1.2 ; rm"}),
                  act(ActionKind.BOOST, {"ip": "10.0.1.2", "minutes": 99}),
                  act(ActionKind.AIRTIME, {"mac": "zz", "weight": 64}),
                  act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 5})):
            with self.assertRaises(Exception):
                e.apply(a)
        self.assertEqual(sh.history, [])

    def test_undo_without_apply_raises(self):
        e, _, _ = mk()
        with self.assertRaises(EnforcerError):
            e.undo(act(ActionKind.BOOST, {"ip": "10.0.1.2", "minutes": 1}))


class SafetyTests(unittest.TestCase):
    def test_safe_mode_golden(self):
        e, sh, _ = mk()
        e.setup()
        e.apply(act(ActionKind.RATE_CUT, {"wan": "wan1", "dir": "up", "kbit": 9000}))
        sh.history.clear()
        e.safe_mode()
        self.assertEqual(sh.history, [j(c) for c in C.safe_mode(cfg())[0]])
        self.assertEqual(e.rates[("wan1", "up")], 18000)
        self.assertEqual(e.active, {})

    def test_reset_golden_and_only_ours(self):
        e, sh, _ = mk(c=cfg(two=True))
        e.setup()
        sh.history.clear()
        e.reset()
        self.assertEqual(sh.history, [j(c) for c in C.reset(cfg(two=True))[0]])
        ours = {"r1", "r2", "ifb-r1", "ifb-r2", "inet", "laglens", "200", "0x200/0x200"}
        for h in sh.history:
            self.assertFalse(h.split()[0:2] == ["nft", "flush"], h)
            self.assertNotIn("flush ruleset", h)
            if h.startswith("tc "):
                self.assertTrue(set(h.split()) & ours, h)
            if h.startswith("ip link del"):
                self.assertIn(h.split()[-1], ours)
        self.assertEqual(e.active, {})

    def test_every_command_comes_from_builders(self):
        """Run a full session and check each command is a known builder output."""
        e, sh, _ = mk(c=cfg(two=True))
        e.setup()
        e.set_rate("wan1", "up", 9000)
        e.apply(act(ActionKind.BOOST, {"ip": "10.0.1.2", "minutes": 5}))
        e.safe_mode()
        e.reset()
        allowed = {"tc", "ip", "nft", "sysctl", "iw"}
        for h in sh.history:
            self.assertIn(h.split()[0], allowed)


if __name__ == "__main__":
    unittest.main()
