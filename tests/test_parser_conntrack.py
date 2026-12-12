import unittest

from laglens.parsers.conntrack import lan_flows, parse_conntrack
from tests._fx import read, real


class ConntrackTest(unittest.TestCase):
    def setUp(self):
        self.entries = parse_conntrack(read("synthetic_conntrack.txt"))

    def test_entries(self):
        self.assertEqual(len(self.entries), 5)
        e = self.entries[0]
        self.assertEqual((e.proto, e.family, e.src, e.sport, e.dst, e.dport),
                         ("udp", 4, "10.0.1.2", 51820, "192.0.2.10", 19305))
        self.assertEqual((e.orig_packets, e.orig_bytes, e.reply_packets, e.reply_bytes, e.mark),
                         (1520, 304000, 1490, 1490000, 174))
        self.assertEqual(e.mark, 0xAE)
        t = self.entries[1]
        self.assertEqual((t.proto, t.dport, t.reply_bytes, t.mark), ("tcp", 443, 145000000, 136))

    def test_lan_flows(self):
        flows = lan_flows(self.entries, "10.0.1.0/24", "fd00:1::/64")
        self.assertEqual(len(flows), 4)
        self.assertEqual(flows[0].key, "udp|10.0.1.2|51820|192.0.2.10|19305")
        v6 = flows[2]
        self.assertEqual((v6.family, v6.lan_ip, v6.lan_port, v6.remote_ip, v6.remote_port),
                         (6, "fd00:1::2", 40000, "fd00:3::2", 3074))
        self.assertFalse(any(f.proto == "icmp" or f.lan_ip == "10.0.2.1" for f in flows))

    def test_garbage(self):
        self.assertEqual(parse_conntrack("conntrack v1.4: 5 flow entries\n\n"), [])

    def test_accounting_bytes_with_family_token(self):
        """With accounting on, `-o extended` prepends ipv4/ipv6; bytes/packets must still parse."""
        line = ("ipv4     2 tcp      6 431999 ESTABLISHED "
                "src=10.0.1.2 dst=203.0.113.50 sport=40312 dport=443 packets=52000 bytes=2800000 "
                "src=203.0.113.50 dst=10.0.1.2 sport=443 dport=40312 packets=98000 "
                "bytes=145000000 [ASSURED] mark=0 use=1")
        (e,) = parse_conntrack(line)
        self.assertEqual(e.family, 4)
        self.assertGreater(e.orig_bytes, 0)
        self.assertGreater(e.reply_bytes, 0)
        self.assertEqual((e.orig_bytes, e.reply_bytes), (2800000, 145000000))

    def test_real(self):
        files = real("real_conntrack_*")
        if not files:
            self.skipTest("no fixtures/real_conntrack_*")
        for p in files:
            with open(p) as f:
                self.assertGreaterEqual(len(parse_conntrack(f.read())), 1, p)
