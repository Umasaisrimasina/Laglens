"""Golden tests: builders vs the recipes in docs/02 section 6."""
import re
import unittest

from laglens.core.config import Config, Device, Wan, Wifi
from laglens.core.shell import Shell
from laglens.net import commands as C


def wan(**kw):
    d = dict(name="wan1", iface="r1", ifb="ifb-r1", down_kbit=100000, up_kbit=20000,
             probe_target="10.0.3.2", shape_frac=0.9)
    d.update(kw)
    return Wan(**d)


def cfg(wifi=True):
    return Config(lan_iface="r0", wans=[wan()],
                  devices=[Device(name="a", ip="10.0.1.2", mac="aa:bb:cc:dd:ee:01"),
                           Device(name="b", ip="10.0.1.3")],
                  wifi=Wifi(iface="wlan0" if wifi else ""))


CAKE_COMMON = [
    ["tc", "qdisc", "replace", "dev", "r1", "root", "cake", "bandwidth", "18000kbit",
     "diffserv4", "dual-srchost", "nat"],
    ["ip", "link", "add", "ifb-r1", "type", "ifb"],
    ["ip", "link", "set", "ifb-r1", "up"],
    ["tc", "qdisc", "del", "dev", "r1", "ingress"],
    ["tc", "qdisc", "add", "dev", "r1", "handle", "ffff:", "ingress"],
]
CAKE_IFB = ["tc", "qdisc", "replace", "dev", "ifb-r1", "root", "cake", "bandwidth",
            "90000kbit", "diffserv4", "dual-dsthost", "nat", "ingress"]
CAKE_UNDO = [["tc", "qdisc", "del", "dev", "r1", "root"],
             ["tc", "qdisc", "del", "dev", "r1", "ingress"],
             ["ip", "link", "del", "ifb-r1"]]
FILTER = ["tc", "filter", "add", "dev", "r1", "parent", "ffff:", "protocol", "all",
          "prio", "10", "matchall"]


class CakeTests(unittest.TestCase):
    def test_with_ctinfo(self):
        cmds, undo = C.cake_setup(wan(), "r0", True)
        want = CAKE_COMMON + [FILTER + ["action", "ctinfo", "dscp", "63", "128", "action",
                                        "mirred", "egress", "redirect", "dev", "ifb-r1"],
                              CAKE_IFB]
        self.assertEqual(cmds, want)
        self.assertEqual(undo, CAKE_UNDO)

    def test_without_ctinfo(self):
        cmds, _ = C.cake_setup(wan(), "r0", False)
        self.assertEqual(cmds[5], FILTER + ["action", "mirred", "egress", "redirect",
                                            "dev", "ifb-r1"])
        self.assertNotIn("ctinfo", [a for c in cmds for a in c])

    def test_rate(self):
        cmds, undo = C.cake_rate("ifb-r1", 50000, prev_kbit=90000)
        self.assertEqual(cmds, [["tc", "qdisc", "change", "dev", "ifb-r1", "root", "cake",
                                 "bandwidth", "50000kbit"]])
        self.assertEqual(undo[0][-1], "90000kbit")


class NftTests(unittest.TestCase):
    def test_table_twins(self):
        s = C.nft_table("r0")
        self.assertTrue(s.startswith("table inet laglens {\n"))
        for n in ("voice", "game", "video", "bulk"):
            self.assertIn(f"set {n}4 {{ type ipv4_addr . inet_proto . inet_service; "
                          "flags timeout; timeout 60s; }", s)
            self.assertIn(f"set {n}6 {{ type ipv6_addr . inet_proto . inet_service; "
                          "flags timeout; timeout 60s; }", s)
        for n in ("bulkhost", "boost", "path2_"):
            self.assertIn(f"set {n}4 {{ type ipv4_addr; flags timeout; }}", s)
            self.assertIn(f"set {n}6 {{ type ipv6_addr; flags timeout; }}", s)
        self.assertIn('iifname "r0" ip  saddr . meta l4proto . th sport @voice4 ip  dscp set ef'
                      "  ct mark set ct mark and 0xffffff00 or 0xae", s)
        self.assertIn('iifname "r0" ip6 saddr . meta l4proto . th sport @voice6 ip6 dscp set ef'
                      "  ct mark set ct mark and 0xffffff00 or 0xae", s)
        self.assertIn("@game4 ip  dscp set cs4  ct mark set ct mark and 0xffffff00 or 0xa0", s)
        self.assertIn("@video6 ip6 dscp set af41  ct mark set ct mark and 0xffffff00 or 0xa2", s)
        self.assertIn("@bulkhost6 ip6 dscp set cs1 ct mark set ct mark and 0xffffff00 or 0x88", s)
        self.assertIn("@boost4 ip  dscp set ef ct mark set ct mark and 0xffffff00 or 0xae", s)
        # boost rules come after bulkhost rules (last wins)
        self.assertLess(s.index("@bulkhost4 "), s.index("@boost4 ip"))
        self.assertIn('ct state new ip6 saddr @path2_6 ct mark set ct mark or 0x200', s)
        self.assertIn("ct mark and 0x200 == 0x200 meta mark set meta mark or 0x200", s)
        self.assertEqual(s.count("{"), s.count("}") + 0)

    def test_chain_names_not_nft_keywords(self):
        # `chain fwd` was rejected by the kernel's nft (fwd is a statement keyword)
        for fb in (False, True):
            s = C.nft_table("r0", fallback=fb)
            names = re.findall(r"chain (\w+) \{", s)
            self.assertTrue(names)
            for n in names:
                self.assertTrue(n.startswith("mark_"), n)
        self.assertIn("chain mark_fwd {", C.nft_table("r0"))
        self.assertIn("chain mark_pre {", C.nft_table("r0"))

    def test_fallback(self):
        s = C.nft_table("r0", fallback=True)
        self.assertNotIn("0xffffff00", s)
        self.assertNotIn("path2", s)
        self.assertTrue(s.index("@boost6") < s.index('ct mark set ip dscp or 0x80'))
        self.assertIn('iifname "r0" ct mark set ip dscp or 0x80', s)
        self.assertIn('iifname "r0" ct mark set ip6 dscp or 0x80', s)

    def test_add_del(self):
        cmds, undo = C.nft_add("voice4", "10.0.1.2 . udp . 51820", 60)
        self.assertEqual(cmds, [["nft", "add", "element", "inet", "laglens", "voice4",
                                 "{ 10.0.1.2 . udp . 51820 timeout 60s }"]])
        self.assertEqual(undo, [["nft", "delete", "element", "inet", "laglens", "voice4",
                                 "{ 10.0.1.2 . udp . 51820 }"]])
        cmds, _ = C.nft_del("voice4", "10.0.1.2 . udp . 51820")
        self.assertEqual(cmds, undo)
        self.assertEqual(C.nft_add("bulkhost6", "fd00:1::5", 120)[0][0][-1],
                         "{ fd00:1::5 timeout 120s }")

    def test_refresh_v4_v6(self):
        cmds, undo = C.nft_refresh("voice4", "10.0.1.2 . udp . 51820", 60)
        self.assertEqual(cmds, [
            ["nft", "destroy", "element", "inet", "laglens", "voice4", "{ 10.0.1.2 . udp . 51820 }"],
            ["nft", "add", "element", "inet", "laglens", "voice4",
             "{ 10.0.1.2 . udp . 51820 timeout 60s }"]])
        self.assertEqual(undo, C.nft_del("voice4", "10.0.1.2 . udp . 51820")[0])
        cmds, _ = C.nft_refresh("game6", "2001:db8::2 . tcp . 3074", 60)
        self.assertEqual(cmds[1][-1], "{ 2001:db8::2 . tcp . 3074 timeout 60s }")
        self.assertEqual(C.nft_refresh("boost6", "fd00:1::5", 600)[0][0][-1], "{ fd00:1::5 }")
        for s, e, t in (("voice4", "10.0.1.2; x . udp . 1", 60), ("voice4", "fd00::1 . udp . 1", 60),
                        ("voice4", "10.0.1.2 . udp . 1", 0), ("voice4", "10.0.1.2 . udp . 1", None)):
            with self.assertRaises(ValueError, msg=(s, e, t)):
                C.nft_refresh(s, e, t)

    def test_refresh_legacy_without_destroy(self):
        cmds, undo = C.nft_refresh("voice4", "10.0.1.2 . udp . 51820", 60, destroy=False)
        self.assertEqual([c[1] for c in cmds], ["add", "delete", "add"])   # never ENOENT
        self.assertNotIn("destroy", [c[1] for c in cmds])
        self.assertIn("timeout 60s", cmds[2][-1])
        self.assertNotIn("timeout", cmds[0][-1])
        self.assertEqual(undo, C.nft_del("voice4", "10.0.1.2 . udp . 51820")[0])

    def test_rejects_bad_input(self):
        for s, e in (("voice4", "10.0.1.2; reboot . udp . 1"), ("voice4", "fd00::1 . udp . 1"),
                     ("voice4", "10.0.1.2 . gre . 1"), ("voice4", "10.0.1.2 . udp . 99999"),
                     ("voice4", "10.0.1.2"), ("bulkhost4", "10.0.1.2 . udp . 1"),
                     ("evil4 }", "10.0.1.2 . udp . 1")):
            with self.assertRaises(ValueError, msg=(s, e)):
                C.nft_add(s, e, 60)
        with self.assertRaises(ValueError):
            C.nft_add("voice4", "10.0.1.2 . udp . 1", 0)


class PathAirtimeTests(unittest.TestCase):
    def test_path(self):
        cmds, undo = C.path_setup(wan(iface="r2", ifb="ifb-r2"), "10.0.4.2")
        self.assertEqual(cmds, [
            ["ip", "route", "replace", "default", "via", "10.0.4.2", "dev", "r2", "table", "200"],
            ["ip", "rule", "add", "fwmark", "0x200/0x200", "lookup", "200", "priority", "100"],
            ["sysctl", "-w", "net.ipv4.conf.r2.rp_filter=2"]])
        self.assertEqual(undo, [["ip", "rule", "del", "fwmark", "0x200/0x200", "lookup", "200"],
                                ["ip", "route", "flush", "table", "200"]])
        with self.assertRaises(ValueError):
            C.path_setup(wan(), "10.0.4.2; id")

    def test_airtime(self):
        cmds, undo = C.airtime("wlan0", "AA:BB:CC:DD:EE:01", 64)
        self.assertEqual(cmds, [["iw", "dev", "wlan0", "station", "set", "aa:bb:cc:dd:ee:01",
                                 "airtime_weight", "64"]])
        self.assertEqual(undo[0][-1], "256")
        with self.assertRaises(ValueError):
            C.airtime("wlan0", "aa:bb:cc:dd:ee:01; id", 64)


class SafeResetTests(unittest.TestCase):
    RULES = [["nft", "delete", "table", "inet", "laglens"],
             ["ip", "rule", "del", "fwmark", "0x200/0x200", "lookup", "200"],
             ["ip", "route", "flush", "table", "200"],
             ["iw", "dev", "wlan0", "station", "set", "aa:bb:cc:dd:ee:01",
              "airtime_weight", "256"]]

    def test_safe_mode(self):
        cmds, _ = C.safe_mode(cfg())
        self.assertEqual(cmds, self.RULES + [
            ["tc", "qdisc", "change", "dev", "r1", "root", "cake", "bandwidth", "18000kbit"],
            ["tc", "qdisc", "change", "dev", "ifb-r1", "root", "cake", "bandwidth", "90000kbit"]])

    def test_safe_mode_without_wifi(self):
        cmds, _ = C.safe_mode(cfg(wifi=False))
        self.assertFalse(any(c[0] == "iw" for c in cmds))

    def test_reset(self):
        cmds, _ = C.reset(cfg())
        self.assertEqual(cmds, self.RULES + CAKE_UNDO)

    def test_dry_run_history(self):
        sh = Shell(dry_run=True)
        for c in C.cake_setup(wan(), "r0", True)[0]:
            sh.run(c)
        self.assertEqual(len(sh.history), 7)
        self.assertTrue(sh.history[0].startswith("tc qdisc replace dev r1 root cake"))


if __name__ == "__main__":
    unittest.main()
