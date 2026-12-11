"""Real-kernel check that nft_refresh restores a 60 s timeout (Linux, root, nft only).

Runs inside `unshare -n` so the host ruleset is never touched. Skipped elsewhere."""
import os
import re
import shutil
import subprocess
import sys
import unittest

from laglens.net import commands as C

ON = (sys.platform.startswith("linux") and hasattr(os, "geteuid") and os.geteuid() == 0
      and shutil.which("nft") and shutil.which("unshare"))

SETUP = ("add table inet laglens\n"
         "add set inet laglens voice4 { type ipv4_addr . inet_proto . inet_service; "
         "flags timeout; timeout 60s; }\n")


@unittest.skipUnless(ON, "needs Linux, root, nft and unshare")
class NftRefreshKernel(unittest.TestCase):
    def test_refresh_resets_expiry(self):
        cmds, _ = C.nft_refresh("voice4", "10.9.9.9 . udp . 5000", 60)
        script = "\n".join(" ".join(c[1:]) for c in cmds) + "\n"
        sh = (f"nft -f - <<'EOF1'\n{SETUP}EOF1\n"
              f"nft -f - <<'EOF2'\n{script}EOF2\n"       # absent element: destroy must not fail
              "sleep 3\n"
              f"nft -f - <<'EOF3'\n{script}EOF3\n"       # present element: refresh
              "nft list set inet laglens voice4\n")
        out = subprocess.run(["unshare", "-n", "sh", "-c", sh], capture_output=True,
                             text=True, timeout=30, check=True).stdout
        m = re.search(r"expires (?:(\d+)m)?(\d+)s", out)
        self.assertIsNotNone(m, out)
        self.assertGreater(int(m.group(1) or 0) * 60 + int(m.group(2)), 55, out)

    def test_fallback_recipe_resets_expiry(self):
        """destroy=False: add, delete, add of one key in one transaction. UNVERIFIED until run on the VM."""
        cmds, _ = C.nft_refresh("voice4", "10.9.9.9 . udp . 5000", 60, destroy=False)
        script = "\n".join(" ".join(c[1:]) for c in cmds) + "\n"
        sh = (f"nft -f - <<'EOF1'\n{SETUP}EOF1\n"
              f"nft -f - <<'EOF2'\n{script}EOF2\n"       # absent element
              "sleep 3\n"
              f"nft -f - <<'EOF3'\n{script}EOF3\n"       # present element: refresh
              f"nft -f - <<'EOF4'\n{script}{script}EOF4\n"  # same key twice in one batch
              "nft list set inet laglens voice4\n")
        out = subprocess.run(["unshare", "-n", "sh", "-c", sh], capture_output=True,
                             text=True, timeout=30, check=True).stdout
        m = re.search(r"expires (?:(\d+)m)?(\d+)s", out)
        self.assertIsNotNone(m, out)
        self.assertGreater(int(m.group(1) or 0) * 60 + int(m.group(2)), 55, out)


if __name__ == "__main__":
    unittest.main()
