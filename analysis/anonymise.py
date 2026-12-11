#!/usr/bin/env python3
"""Replace IPs and MACs in a results tree with role names before commit (D16).

  python3 analysis/anonymise.py results/<date> --out results/<date>_anon [--map-out private_map.json]

Copies text files (.txt .json .jsonl .csv .md .log) with addresses replaced; other files are
skipped. The input is never changed, and --out must not exist or must be empty.
Known lab addresses get fixed role names (below, plus --map FILE of {"addr": "role"});
any other address becomes host-N, numbered in order of first appearance over the sorted file
list, so the result is deterministic. The mapping is NOT written next to the output: use
--map-out to save it somewhere private (it would undo the anonymisation). Loopback,
0.0.0.0 and netmasks are kept.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".json", ".jsonl", ".csv", ".md", ".log"}
ROLES = {  # lab/testbed.sh addressing
    "10.0.1.2": "call_client", "10.0.1.1": "router_lan", "10.0.2.1": "router_wan",
    "10.0.2.2": "isp_edge", "10.0.3.1": "isp_core", "10.0.3.2": "server",
    "10.0.4.1": "router_bridge", "10.0.4.11": "tv1", "10.0.4.12": "tv2", "10.0.4.13": "tv3",
    "10.0.4.20": "game", "10.0.5.1": "router_wan2", "10.0.5.2": "isp2_edge",
    "10.0.6.1": "isp2_core", "10.0.6.2": "server_wan2",
    "fd00:1::2": "call_client", "fd00:1::1": "router_lan", "fd00:2::1": "router_wan",
    "fd00:2::2": "isp_edge", "fd00:3::1": "isp_core", "fd00:3::2": "server",
    "fd00:4::1": "router_bridge", "fd00:4::11": "tv1", "fd00:4::12": "tv2", "fd00:4::13": "tv3",
    "fd00:4::20": "game",
}
KEEP = {"127.0.0.1", "0.0.0.0", "::1", "::"}
MAC_RE = re.compile(r"(?<![0-9A-Fa-f:])(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:])")
V4_RE = re.compile(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.]*\d)")
V6_RE = re.compile(
    r"(?<![0-9A-Za-z:])(?:(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}"
    r"|(?:[0-9A-Fa-f]{1,4}:){1,7}:(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4}){0,6})?"
    r"|::(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4}){0,6}))(?![0-9A-Za-z:])")


class Anonymiser:
    def __init__(self, roles=None):
        self.roles = dict(ROLES)
        self.roles.update(roles or {})
        self.seen = {}
        self._n = 0

    def role(self, addr, kind):
        key = addr.lower()
        if key in KEEP or (kind == "v4" and (addr.startswith("255.") or addr.startswith("127."))):
            return addr
        if kind == "v4" and any(int(x) > 255 for x in addr.split(".")):
            return addr  # not an address (version string etc.)
        if key in self.roles:
            self.seen[addr] = self.roles[key]
        elif addr not in self.seen:
            self._n += 1
            self.seen[addr] = f"host-{self._n}"
        return self.seen[addr]

    def text(self, s):
        s = MAC_RE.sub(lambda m: self.role(m.group(0), "mac"), s)
        s = V6_RE.sub(lambda m: self.role(m.group(0), "v6"), s)
        return V4_RE.sub(lambda m: self.role(m.group(0), "v4"), s)


def anonymise_tree(src: Path, dst: Path, roles=None) -> dict:
    if dst.exists() and any(dst.iterdir()):
        raise SystemExit(f"anonymise: {dst} exists and is not empty, not overwriting")
    an = Anonymiser(roles)
    n = 0
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        if f.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            body = f.read_text()
        except UnicodeDecodeError:
            continue
        out = dst / f.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(an.text(body))
        n += 1
    return {"files": n, "mapping": dict(an.seen)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("--out", required=True)
    ap.add_argument("--map", help="JSON file {address: role}")
    ap.add_argument("--map-out", help="write the address-to-role mapping here (keep private)")
    a = ap.parse_args(argv)
    src, dst = Path(a.src), Path(a.out)
    if not src.is_dir():
        print(f"anonymise: {src} is not a folder", file=sys.stderr)
        return 2
    roles = json.loads(Path(a.map).read_text()) if a.map else None
    r = anonymise_tree(src, dst, roles)
    if a.map_out:
        Path(a.map_out).write_text(json.dumps(r["mapping"], indent=2))
    print(f"anonymised {r['files']} files, {len(r['mapping'])} addresses -> {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
