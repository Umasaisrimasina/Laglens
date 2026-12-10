import os
import sys
import unittest

from laglens.core import config
from laglens.core.shell import Shell
from laglens.sense.collector import Collector


@unittest.skipUnless(sys.platform.startswith("linux") and hasattr(os, "geteuid") and os.geteuid() == 0
                     and os.environ.get("LAGLENS_LAB_NETNS"),
                     "needs Linux, root and a lab namespace (set LAGLENS_LAB_NETNS=ll-rtr)")
class CollectorLabSmoke(unittest.TestCase):
    def test_sample_in_lab_namespace(self):
        cfg = config.load("configs/lab.json")
        c = Collector(cfg, Shell(dry_run=False, netns=os.environ["LAGLENS_LAB_NETNS"]))
        try:
            c.sample()
            s = c.sample()
        finally:
            c.close()
        self.assertIn("wan1", s.wans)
        self.assertIsNotNone(s.wans["wan1"].rx_bps)


if __name__ == "__main__":
    unittest.main()
