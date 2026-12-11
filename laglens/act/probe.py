"""Capability probe (docs/02 5.9, spec 04 req 1). Read-only checks via an injected Shell."""
from __future__ import annotations

import re

from laglens.core.contracts import Capabilities, Level
from laglens.core.config import _LEVEL_ORDER as _ORDER  # one int mapping (0 = FULL)
from laglens.core.shell import _SSH_RE


def _override(value) -> Level | None:
    if value is None:
        return None
    if isinstance(value, Level):
        return value
    if isinstance(value, str):
        return Level(value.upper())
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(_ORDER):
        return _ORDER[value]
    raise ValueError(f"invalid level_override: {value!r}")


def _iw_phy(cfg, shell) -> str:
    ssh = cfg.wifi.ssh
    if not ssh:
        return shell.read(["iw", "phy"])
    if ssh.startswith("-") or not _SSH_RE.match(ssh):
        raise ValueError(f"invalid ssh target: {ssh!r}")
    return shell.read(["ssh", "-o", "BatchMode=yes", "--", ssh, "iw phy"])


def _nft_has_destroy(text) -> bool:
    """`destroy element` needs nft >= 1.0.8. An unparseable version is assumed fine."""
    m = re.search(r"v(\d+)\.(\d+)\.(\d+)", text or "")
    return True if not m else tuple(int(x) for x in m.groups()) >= (1, 0, 8)


def _kernel_has_destroy(text) -> bool:
    """`destroy element` needs kernel >= 6.3. An unparseable release is assumed fine."""
    m = re.match(r"\s*(\d+)\.(\d+)", text or "")
    return True if not m else (int(m.group(1)), int(m.group(2))) >= (6, 3)


def probe(cfg, shell) -> Capabilities:
    cake = shell.ok(["modinfo", "sch_cake"])
    ifb = shell.ok(["modinfo", "ifb"])
    ctinfo = shell.ok(["modinfo", "act_ctinfo"])
    nft = shell.ok(["nft", "--version"])
    nft_destroy = (_nft_has_destroy(shell.read(["nft", "--version"]))
                   and _kernel_has_destroy(shell.read(["uname", "-r"]))) if nft else True
    conntrack = shell.ok(["conntrack", "--version"])

    wifi_iface = cfg.wifi.iface
    airtime = aql = False
    if wifi_iface:
        iw = _iw_phy(cfg, shell)
        airtime = "AIRTIME_FAIRNESS" in iw
        aql = "AQL" in iw

    notes: list[str] = []
    if not cake:
        notes.append("sch_cake missing: no shaping")
    if not nft:
        notes.append("nft missing: no marking")
    if not nft_destroy:
        notes.append("nft < 1.0.8 or kernel < 6.3: no `destroy element`, timeouts refresh with add+delete+add")
    if cake and not ifb:
        notes.append("ifb missing: no ingress shaping")
    if not ctinfo:
        notes.append("act_ctinfo missing: ingress without DSCP restore")
    if not conntrack:
        notes.append("conntrack missing")

    if cake and nft and wifi_iface and airtime:
        level = Level.FULL
    elif cake and nft and wifi_iface:
        level = Level.PARTIAL
    elif cake and nft:
        level = Level.ADDON
    else:
        level = Level.DIAGNOSE

    forced = _override(cfg.level_override)
    if forced is not None:
        if forced != level:
            notes.append(f"level_override {forced.value} (probed {level.value})")
        level = forced

    return Capabilities(level=level, cake=cake, ifb=ifb, ctinfo=ctinfo, nft=nft,
                        conntrack=conntrack, airtime=airtime, aql=aql, nft_destroy=nft_destroy,
                        wifi_iface=wifi_iface, notes=notes)
