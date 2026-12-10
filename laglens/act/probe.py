"""Capability probe (docs/02 5.9, spec 04 req 1). Read-only checks via an injected Shell."""
from __future__ import annotations

from laglens.core.contracts import Capabilities, Level
from laglens.core.shell import _SSH_RE

# Integer level_override maps by severity order (0 = most capable).
_ORDER = [Level.FULL, Level.PARTIAL, Level.ADDON, Level.DIAGNOSE]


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


def probe(cfg, shell) -> Capabilities:
    cake = shell.ok(["modinfo", "sch_cake"])
    ifb = shell.ok(["modinfo", "ifb"])
    ctinfo = shell.ok(["modinfo", "act_ctinfo"])
    nft = shell.ok(["nft", "--version"])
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
                        conntrack=conntrack, airtime=airtime, aql=aql,
                        wifi_iface=wifi_iface, notes=notes)
