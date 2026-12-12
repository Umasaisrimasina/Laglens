"""Parser and checks for lab/mark_check.sh: reads `nft -n list set` samples and judges the
daemon's mark refresh. EMULATED, SMOKE ONLY, UNVERIFIED until run on the Linux VM.

Usage: nft_expires.py RUN_DIR CLIENT_IP BOOST(0|1) BOOST_MIN
Sample file format: blocks that start with a `# <epoch>` line followed by nft output."""
import json
import re
import sys
from pathlib import Path

DUR = re.compile(r"(\d+)(ms|d|h|m|s)")
UNIT = {"d": 86400.0, "h": 3600.0, "m": 60.0, "s": 1.0, "ms": 0.001}
LABEL = "EMULATED, SMOKE ONLY, UNVERIFIED until run on the VM"
NO_FILE = "No such file"


def secs(text):
    return sum(int(n) * UNIT[u] for n, u in DUR.findall(text))


def element_pattern(ip):
    """Element `IP [. proto . port] [timeout T] expires E`; the port may be a service name."""
    return (r"(%s(?: \. [\w-]+ \. [\w-]+)?)\s+(?:timeout \S+\s+)?expires\s+([0-9a-z]+)"
            % re.escape(ip))


def blocks(text):
    """[(ts, body)] for each `# ts` block."""
    out, ts, buf = [], None, []
    for line in text.splitlines():
        if line.startswith("# "):
            if ts is not None:
                out.append((ts, "\n".join(buf)))
            ts, buf = float(line[2:]), []
        else:
            buf.append(line)
    if ts is not None:
        out.append((ts, "\n".join(buf)))
    return out


def post_table(text):
    """Blocks from the first successful listing on (earlier ones predate the daemon's table)."""
    bl = blocks(text)
    for i, (_, body) in enumerate(bl):
        if NO_FILE not in body:
            return bl[i:]
    return []


def series(text, pattern):
    """{element key: [(ts, expires_s)]}."""
    out = {}
    for ts, body in blocks(text):
        for m in re.finditer(pattern, body):
            out.setdefault(m.group(1), []).append((ts, secs(m.group(2))))
    return out


def judge_refresh(bulk):
    """(refreshed, evidence) from {key: [(ts, expires_s)]}."""
    for key, pts in bulk.items():
        vals = [v for _, v in pts]
        fell = False
        for a, b in zip(vals, vals[1:]):
            fell = fell or b < a - 1
            if fell and b > a + 1 and b >= 55:
                return True, f"{key}: expires rose again to {b:g} s after falling"
        if pts and pts[-1][0] - pts[0][0] >= 62 and pts[-1][1] >= 55 and vals[0] >= 55:
            return True, (f"{key}: still present with expires {pts[-1][1]:g} s "
                          f"after {pts[-1][0] - pts[0][0]:g} s")
    return False, ""


def check(d, ip, boost, boost_min):
    d = Path(d)
    pat = element_pattern(ip)
    fails, rep = [], {"label": LABEL}

    samples = (d / "mark_samples.txt").read_text()
    bulk = series("\n".join(f"# {ts}\n{b}" for ts, b in post_table(samples)), pat)
    rep["bulk_elements"] = len(bulk)
    if not bulk:
        fails.append(f"no bulk4 elements for {ip}")
    refreshed, how = judge_refresh(bulk)
    rep["refreshed"], rep["refresh_evidence"] = refreshed, how
    if bulk and not refreshed:
        fails.append("no element showed a daemon refresh (expires never rose, "
                     "none survived 62 s at >= 55 s)")

    if boost:
        rp = d / "boost_response.json"
        resp = rp.read_text() if rp.exists() else ""
        rep["boost_response"] = resp.strip()[:300]
        if '"queued": true' not in resp.replace('":true', '": true'):
            fails.append("boost POST was not accepted (see boost_response.json)")
        bsamples = (d / "boost_samples.txt").read_text()
        bs = series("\n".join(f"# {ts}\n{b}" for ts, b in post_table(bsamples)), pat)
        rep["boost_elements"] = len(bs)
        pts = bs.get(ip) or next(iter(bs.values()), [])
        if not pts:
            fails.append(f"boost4 never showed {ip}")
        else:
            vals = [v for _, v in pts]
            rep["boost_expires_first_last"] = [vals[0], vals[-1]]
            if vals[0] > boost_min * 60 + 1:
                fails.append(f"boost expires {vals[0]:g} s exceeds {boost_min * 60} s")
            if any(b > a + 1 for a, b in zip(vals, vals[1:])):
                fails.append("boost expires rose (it is added once and must only count down)")

    errs = []
    tick_classes = {}   # diagnostic: max per-class flow count the daemon logged in `tick` events
    dec = d / "decisions.jsonl"
    if dec.exists():
        for line in dec.read_text().splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "error":
                errs.append(e.get("message") or e.get("where") or "error")
            elif e.get("type") == "tick":
                for cls, n in (e.get("classes") or {}).items():
                    if isinstance(n, int) and n > tick_classes.get(cls, 0):
                        tick_classes[cls] = n
    rep["tick_classes"] = tick_classes
    rep["error_events"] = len(errs)
    if errs:
        fails.append(f"{len(errs)} error events in decisions.jsonl, first: {errs[0]}")
    for name in ("daemon.log", "decisions.jsonl"):
        p = d / name
        if p.exists() and NO_FILE in p.read_text():
            fails.append(f"'{NO_FILE}' in {name}")
    for name in ("mark_samples.txt", "boost_samples.txt"):   # only after the table exists
        p = d / name
        if p.exists() and any(NO_FILE in b for _, b in post_table(p.read_text())):
            fails.append(f"'{NO_FILE}' in {name} after the table existed")
    rep["failures"], rep["ok"] = fails, not fails
    return rep


def main(argv):
    d, ip, boost, boost_min = argv[1], argv[2], argv[3] == "1", int(argv[4])
    rep = check(d, ip, boost, boost_min)
    (Path(d) / "mark_check.json").write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep, indent=2))
    return 1 if rep["failures"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
