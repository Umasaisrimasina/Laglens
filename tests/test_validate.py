import unittest

from laglens.core import validate as v

INJECTIONS = ["eth0; rm -rf /", "eth0; reboot", "$(id)", "10.0.0.1 } ; flush ruleset", "`id`", "a b", "eth0\n"]


class TestValidate(unittest.TestCase):
    def test_ip_valid(self):
        self.assertEqual(v.ip("192.0.2.10"), "192.0.2.10")
        self.assertEqual(v.ip("2001:DB8:0:0::1"), "2001:db8::1")

    def test_ip_invalid(self):
        for bad in ["256.0.0.1", "1.2.3", "", "::g", None, " 192.0.2.1"] + INJECTIONS:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.ip(bad)

    def test_mac(self):
        self.assertEqual(v.mac("00:00:5E:00:53:01"), "00:00:5e:00:53:01")
        for bad in ["00:00:5e:00:53", "zz:00:5e:00:53:01", "00005e005301", "00:00:5e:00:53:01; id", "00:00:5e:00:53:01\n"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.mac(bad)

    def test_iface(self):
        for good in ["eth0", "wlan0.100", "br-lan", "veth_a:1", "a" * 15]:
            self.assertEqual(v.iface(good), good)
        for bad in ["", "a" * 16, None] + INJECTIONS:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.iface(bad)

    def test_cls(self):
        for good in ["voice", "game", "video", "bulk", "best_effort"]:
            self.assertEqual(v.cls(good), good)
        for bad in ["Voice", "gaming", "", None, "voice; id"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.cls(bad)

    def test_minutes(self):
        self.assertEqual(v.minutes(1), 1)
        self.assertEqual(v.minutes(60), 60)
        for bad in [0, 61, -5, "5", 5.0, True, None]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.minutes(bad)

    def test_flow_key(self):
        k = "udp|10.0.1.2|51820|142.250.82.10|19305"
        self.assertEqual(v.flow_key(k), k)
        for bad in ["udp|10.0.1.2|51820|142.250.82.10", "xyz|10.0.1.2|1|1.1.1.1|2",
                    "udp|10.0.1.2|99999|1.1.1.1|2", "udp|10.0.1.2|1|1.1.1.1|2; id"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                v.flow_key(bad)


if __name__ == "__main__":
    unittest.main()
