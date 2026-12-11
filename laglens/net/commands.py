"""Pure command builders for enforcement (docs/02 section 6).

Every builder returns (cmds, undo), each a list of argv lists, and never runs
anything. Pass them to core.shell.Shell.run(). Every interpolated value goes
through core.validate first. nft_table returns an nft script (str), applied
with `nft -f` (NFT_APPLY); NFT_DELETE_TABLE removes it again.
"""
import re

from laglens.core import validate

TABLE = "laglens"
PATH_TABLE = "200"
PATH_MARK = "0x200/0x200"
DEFAULT_WEIGHT = 256

NFT_DELETE_TABLE = ["nft", "delete", "table", "inet", TABLE]

_SET_RE = re.compile(r"(voice|game|video|bulk)[46]|(bulkhost|boost)[46]|path2_[46]")
_ELEM_PROTOS = ("tcp", "udp")
# class -> (nft dscp name, ct mark low byte = DSCP | 0x80)
_CLASS_MARKS = (("voice", "ef", "0xae"), ("game", "cs4", "0xa0"),
                ("video", "af41", "0xa2"), ("bulk", "cs1", "0x88"))


def _kbit(n):
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"invalid kbit (need int >= 1): {n!r}")
    return n


def _ifb(wan):
    return validate.iface(wan.ifb or f"ifb-{wan.iface}")


def _rates(wan):
    """Static shaped rates (up_kbit, down_kbit) = shape_frac x line."""
    return (_kbit(int(wan.up_kbit * wan.shape_frac)),
            _kbit(int(wan.down_kbit * wan.shape_frac)))


def cake_setup(wan, lan_iface, ctinfo):
    """CAKE on WAN egress, download via IFB, optional DSCP restore (ctinfo).

    lan_iface is validated only; the recipe shapes the WAN side.
    """
    w = validate.iface(wan.iface)
    validate.iface(lan_iface)
    ifb = _ifb(wan)
    up, down = _rates(wan)
    redirect = ["action", "mirred", "egress", "redirect", "dev", ifb]
    if ctinfo:
        redirect = ["action", "ctinfo", "dscp", "63", "128"] + redirect
    cmds = [
        ["tc", "qdisc", "replace", "dev", w, "root", "cake", "bandwidth", f"{up}kbit",
         "diffserv4", "dual-srchost", "nat"],
        ["ip", "link", "add", ifb, "type", "ifb"],
        ["ip", "link", "set", ifb, "up"],
        ["tc", "qdisc", "del", "dev", w, "ingress"],
        ["tc", "qdisc", "add", "dev", w, "handle", "ffff:", "ingress"],
        ["tc", "filter", "add", "dev", w, "parent", "ffff:", "protocol", "all",
         "prio", "10", "matchall"] + redirect,
        ["tc", "qdisc", "replace", "dev", ifb, "root", "cake", "bandwidth", f"{down}kbit",
         "diffserv4", "dual-dsthost", "nat", "ingress"],
    ]
    return cmds, _cake_undo(w, ifb)


def _cake_undo(w, ifb):
    return [["tc", "qdisc", "del", "dev", w, "root"],
            ["tc", "qdisc", "del", "dev", w, "ingress"],
            ["ip", "link", "del", ifb]]


def cake_rate(iface, kbit, prev_kbit=None):
    """Change the CAKE rate on an iface (WAN = upload, IFB = download)."""
    i = validate.iface(iface)

    def change(k):
        return [["tc", "qdisc", "change", "dev", i, "root", "cake", "bandwidth",
                 f"{_kbit(k)}kbit"]]
    return change(kbit), (change(prev_kbit) if prev_kbit is not None else [])


def nft_table(lan_iface, fallback=False):
    """The `inet laglens` nft script (IPv4 + IPv6 twins).

    fallback=True: DSCP only in class rules, one final ct-mark-from-dscp rule
    per family, no PATH (docs/02 section 6 fallback).
    """
    lan = validate.iface(lan_iface)
    out = ["table inet laglens {"]
    for name, _, _ in _CLASS_MARKS:
        for fam, typ in (("4", "ipv4_addr"), ("6", "ipv6_addr")):
            out.append(f"  set {name}{fam} {{ type {typ} . inet_proto . inet_service; "
                       "flags timeout; timeout 60s; }")
    for name in ("bulkhost", "boost") + (() if fallback else ("path2_",)):
        for fam, typ in (("4", "ipv4_addr"), ("6", "ipv6_addr")):
            out.append(f"  set {name}{fam} {{ type {typ}; flags timeout; }}")
    out.append("  chain mark_fwd {")
    out.append("    type filter hook forward priority mangle; policy accept;")
    for fam, ip in (("4", "ip "), ("6", "ip6")):
        for name, dscp, mark in _CLASS_MARKS:
            rule = f'    iifname "{lan}" {ip} saddr . meta l4proto . th sport @{name}{fam} {ip} dscp set {dscp}'
            if not fallback:
                rule += f"  ct mark set ct mark and 0xffffff00 or {mark}"
            out.append(rule)
    for fam, ip in (("4", "ip "), ("6", "ip6")):
        for name, dscp, mark in (("bulkhost", "cs1", "0x88"), ("boost", "ef", "0xae")):
            rule = f'    iifname "{lan}" {ip} saddr @{name}{fam} {ip} dscp set {dscp}'
            if not fallback:
                rule += f" ct mark set ct mark and 0xffffff00 or {mark}"
            out.append(rule)
    if fallback:
        out.append(f'    iifname "{lan}" ct mark set ip dscp or 0x80')
        out.append(f'    iifname "{lan}" ct mark set ip6 dscp or 0x80')
    out.append("  }")
    if not fallback:
        out.append("  chain mark_pre {")
        out.append("    type filter hook prerouting priority mangle; policy accept;")
        out.append(f'    iifname "{lan}" ct state new ip  saddr @path2_4 ct mark set ct mark or 0x200')
        out.append(f'    iifname "{lan}" ct state new ip6 saddr @path2_6 ct mark set ct mark or 0x200')
        out.append("    ct mark and 0x200 == 0x200 meta mark set meta mark or 0x200")
        out.append("  }")
    out.append("}")
    return "\n".join(out) + "\n"


NFT_APPLY = ["nft", "-f", "-"]  # script (nft_table) goes to stdin / a temp file


def _elem(set_name, elem):
    """Validate a set name and element; return the element text."""
    if not isinstance(set_name, str) or not _SET_RE.fullmatch(set_name):
        raise ValueError(f"invalid nft set: {set_name!r}")
    if not isinstance(elem, str):
        raise ValueError(f"invalid nft element: {elem!r}")
    parts = elem.split(" . ")
    addr = validate.ip(parts[0])
    if (":" in addr) != set_name.endswith("6"):
        raise ValueError(f"address family does not match set {set_name}: {elem!r}")
    pair = set_name.startswith(("voice", "game", "video", "bulk")) and not set_name.startswith("bulkhost")
    if pair:
        if len(parts) != 3 or parts[1] not in _ELEM_PROTOS or not parts[2].isascii() \
                or not parts[2].isdigit() or int(parts[2]) > 65535:
            raise ValueError(f"invalid nft element (need 'ip . proto . port'): {elem!r}")
        return f"{addr} . {parts[1]} . {int(parts[2])}"
    if len(parts) != 1:
        raise ValueError(f"invalid nft element (need an address): {elem!r}")
    return addr


def _timeout(timeout):
    if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 86400:
        raise ValueError(f"invalid timeout (need int 1-86400): {timeout!r}")
    return f" timeout {timeout}s"


def nft_refresh(set_name, elem, timeout, destroy=True):
    """Insert or refresh an element's timeout (seconds, 1-86400).

    `add element` on an existing element leaves its expiry untouched (kernel kept
    `expires 39s` after 20 s on a 60 s set), so emit `destroy element` (no error when
    the element is absent, nft >= 1.0.8, kernel >= 6.3) then `add element ... timeout`.
    Both lines in one `nft -f` file form one atomic transaction. Undo deletes the element.
    destroy=False (nft < 1.0.8) emits `add` (no-op if present), `delete`, `add ... timeout`
    instead, which never hits ENOENT and is also one transaction."""
    e = _elem(set_name, elem)
    t = _timeout(timeout)
    undo = [["nft", "delete", "element", "inet", TABLE, set_name, f"{{ {e} }}"]]
    if not destroy:
        return ([["nft", "add", "element", "inet", TABLE, set_name, f"{{ {e} }}"],
                 ["nft", "delete", "element", "inet", TABLE, set_name, f"{{ {e} }}"],
                 ["nft", "add", "element", "inet", TABLE, set_name, f"{{ {e}{t} }}"]], undo)
    return ([["nft", "destroy", "element", "inet", TABLE, set_name, f"{{ {e} }}"],
             ["nft", "add", "element", "inet", TABLE, set_name, f"{{ {e}{t} }}"]], undo)


def nft_add(set_name, elem, timeout=None):
    """Add an element, optionally with a timeout in seconds (1-86400).

    First insertion only: it does not refresh an existing element (see nft_refresh)."""
    e = _elem(set_name, elem)
    t = "" if timeout is None else _timeout(timeout)
    return ([["nft", "add", "element", "inet", TABLE, set_name, f"{{ {e}{t} }}"]],
            [["nft", "delete", "element", "inet", TABLE, set_name, f"{{ {e} }}"]])


def nft_del(set_name, elem):
    """Delete an element. Undo re-adds it without a timeout."""
    e = _elem(set_name, elem)
    return ([["nft", "delete", "element", "inet", TABLE, set_name, f"{{ {e} }}"]],
            [["nft", "add", "element", "inet", TABLE, set_name, f"{{ {e} }}"]])


def _path_undo():
    return [["ip", "rule", "del", "fwmark", PATH_MARK, "lookup", PATH_TABLE],
            ["ip", "route", "flush", "table", PATH_TABLE]]


def path_setup(wan2, gw2):
    """Route new marked connections (mark 0x200) via WAN-2. wan2 is a config Wan."""
    w = validate.iface(wan2.iface)
    gw = validate.ip(gw2)
    cmds = [
        ["ip", "route", "replace", "default", "via", gw, "dev", w, "table", PATH_TABLE],
        ["ip", "rule", "add", "fwmark", PATH_MARK, "lookup", PATH_TABLE, "priority", "100"],
        ["sysctl", "-w", f"net.ipv4.conf.{w.replace('.', '/')}.rp_filter=2"],
    ]
    return cmds, _path_undo()


def airtime(wlan, mac, weight, default_weight=DEFAULT_WEIGHT):
    """Set a station's airtime weight (iw). Undo restores default_weight."""
    wl = validate.iface(wlan)
    m = validate.mac(mac)

    def setw(x):
        if isinstance(x, bool) or not isinstance(x, int) or not 1 <= x <= 65535:
            raise ValueError(f"invalid airtime weight (need int 1-65535): {x!r}")
        return [["iw", "dev", wl, "station", "set", m, "airtime_weight", str(x)]]
    return setw(weight), setw(default_weight)


def _teardown_rules(cfg):
    """Delete the nft table and PATH rules; Wi-Fi weights back to default."""
    cmds = [list(NFT_DELETE_TABLE)] + _path_undo()
    if cfg.wifi.iface:
        for d in cfg.devices:
            if d.mac:
                cmds += airtime(cfg.wifi.iface, d.mac, cfg.wifi.default_weight,
                                cfg.wifi.default_weight)[0]
    return cmds


def safe_mode(cfg):
    """Remove all dynamic control; CAKE stays at the static shape_frac x line."""
    cmds = _teardown_rules(cfg)
    for wan in cfg.wans:
        up, down = _rates(wan)
        cmds += cake_rate(wan.iface, up)[0] + cake_rate(_ifb(wan), down)[0]
    return cmds, []


def reset(cfg):
    """Safe mode plus removal of all qdiscs and IFBs (no CAKE rate resets)."""
    cmds = _teardown_rules(cfg)
    for wan in cfg.wans:
        cmds += _cake_undo(validate.iface(wan.iface), _ifb(wan))
    return cmds, []
