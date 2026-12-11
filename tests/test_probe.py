"""Probe levels from fake command outputs (docs/02 5.9)."""
import unittest

from laglens.act.probe import probe
from laglens.core.config import Config, Wan, Wifi
from laglens.core.contracts import Level

IW_AIRTIME = "Wiphy phy0\n\tSupported extended features:\n\t\t* [ AIRTIME_FAIRNESS ]: airtime fairness\n\t\t* [ AQL ]: AQL\n"
IW_PLAIN = "Wiphy phy0\n\tSupported commands:\n\t\t* start_ap\n"


class FakeShell:
    def __init__(self, ok=(), iw=""):
        self.okset = set(ok)
        self.iw = iw
        self.reads = []

    def ok(self, argv):
        return argv[0] in self.okset or (argv[0] == "modinfo" and argv[1] in self.okset)

    def read(self, argv):
        self.reads.append(list(argv))
        return self.iw


def cfg(wifi="wlan0", ssh="", override=None):
    return Config(lan_iface="r0", wans=[Wan(name="w", iface="r1", ifb="ifb-r1", down_kbit=1000,
                                            up_kbit=1000, probe_target="10.0.3.2")],
                  wifi=Wifi(iface=wifi, ssh=ssh), level_override=override)


ALL = {"sch_cake", "ifb", "act_ctinfo", "nft", "conntrack"}


class ProbeTest(unittest.TestCase):
    def test_full(self):
        c = probe(cfg(), FakeShell(ALL, IW_AIRTIME))
        self.assertEqual(c.level, Level.FULL)
        self.assertTrue(c.airtime and c.aql and c.cake and c.ifb and c.ctinfo and c.nft and c.conntrack)
        self.assertEqual(c.wifi_iface, "wlan0")

    def test_old_nft_version_degrades_with_note(self):
        s = FakeShell(ALL, IW_AIRTIME)
        s.read = lambda argv: "nftables v1.0.6 (Lester Gooch #5)\n" if argv[0] == "nft" else IW_AIRTIME
        c = probe(cfg(), s)
        self.assertFalse(c.nft_destroy)
        self.assertEqual(c.level, Level.FULL)
        self.assertTrue(any("nft < 1.0.8" in n for n in c.notes))
        s.read = lambda argv: "nftables v1.0.9 (Old Doris #3)\n" if argv[0] == "nft" else IW_AIRTIME
        self.assertTrue(probe(cfg(), s).nft_destroy)

    def test_old_kernel_disables_destroy_even_with_new_nft(self):
        def rd(release):
            return lambda argv: ("nftables v1.0.9 (Old Doris #3)\n" if argv[0] == "nft"
                                 else release if argv[0] == "uname" else IW_AIRTIME)
        s = FakeShell(ALL, IW_AIRTIME)
        s.read = rd("5.15.0-100-generic\n")
        c = probe(cfg(), s)
        self.assertFalse(c.nft_destroy)
        self.assertTrue(any("kernel < 6.3" in n for n in c.notes))
        s.read = rd("6.3.1\n")
        self.assertTrue(probe(cfg(), s).nft_destroy)
        s.read = rd("6.8.0-45-generic\n")
        self.assertTrue(probe(cfg(), s).nft_destroy)

    def test_partial(self):
        c = probe(cfg(), FakeShell(ALL, IW_PLAIN))
        self.assertEqual(c.level, Level.PARTIAL)
        self.assertFalse(c.airtime)

    def test_addon(self):
        s = FakeShell(ALL, IW_AIRTIME)
        c = probe(cfg(wifi=""), s)
        self.assertEqual(c.level, Level.ADDON)
        self.assertEqual([r for r in s.reads if r[0] not in ("nft", "uname")], [])   # no iw read

    def test_diagnose_missing_cake_or_nft(self):
        self.assertEqual(probe(cfg(), FakeShell(ALL - {"sch_cake"}, IW_AIRTIME)).level, Level.DIAGNOSE)
        c = probe(cfg(), FakeShell(ALL - {"nft"}, IW_AIRTIME))
        self.assertEqual(c.level, Level.DIAGNOSE)
        self.assertFalse(c.nft)

    def test_missing_ctinfo_noted_but_level_kept(self):
        c = probe(cfg(), FakeShell(ALL - {"act_ctinfo"}, IW_AIRTIME))
        self.assertEqual(c.level, Level.FULL)
        self.assertFalse(c.ctinfo)
        self.assertTrue(any("act_ctinfo" in n for n in c.notes))

    def test_override_wins(self):
        c = probe(cfg(override=2), FakeShell(ALL, IW_AIRTIME))
        self.assertEqual(c.level, Level.ADDON)
        c = probe(cfg(override=3), FakeShell(ALL, IW_AIRTIME))
        self.assertEqual(c.level, Level.DIAGNOSE)
        c = probe(cfg(override=0), FakeShell(set(), ""))
        self.assertEqual(c.level, Level.FULL)

    def test_ssh_iw(self):
        s = FakeShell(ALL, IW_AIRTIME)
        c = probe(cfg(ssh="root@10.0.0.2"), s)
        self.assertEqual(c.level, Level.FULL)
        self.assertEqual([r for r in s.reads if r[0] not in ("nft", "uname")][0][:4], ["ssh", "-o", "BatchMode=yes", "--"])

    def test_bad_ssh_rejected(self):
        with self.assertRaises(ValueError):
            probe(cfg(ssh="-oProxyCommand=x"), FakeShell(ALL, IW_AIRTIME))


if __name__ == "__main__":
    unittest.main()
