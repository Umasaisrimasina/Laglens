"""Enforcer: the only module that changes the kernel (docs/02 5.10, section 6).

Every command comes from laglens/net/commands.py builders and runs through the
injected Shell. A failed apply runs that action's undo and re-raises. Only our
own objects are touched (inet laglens table, our IFBs, ip rule priority 100 /
table 200, qdiscs on configured WAN interfaces).

Action.params contract (policy fills these):
  RATE_CUT  {"wan": name, "dir": "up"|"down", "kbit": int}
  HOST_BULK {"ip": ip}            nft bulkhost4/6, timeout = action.ttl_s
  BOOST     {"ip": ip, "minutes": int}   nft boost4/6, timeout = minutes
  AIRTIME   {"mac": mac, "weight": int}
  PATH      {"ip": ip}            nft path2_4/6 (needs 2 WANs, no nft fallback)
  MARK      {"cls": voice|game|video|bulk, "ip": ip, "proto": tcp|udp,
             "port": int, "family": 4|6}   timeout MARK_TTL_S
apply() stores the revert recipe in action.undo = {"cmds": [argv, ...], ...}.
"""
import os
import tempfile

from laglens.core import validate
from laglens.core.contracts import ActionKind
from laglens.core.shell import ShellError
from laglens.net import commands as C

MARK_TTL_S = 60
MARK_CLASSES = ("voice", "game", "video", "bulk")


class EnforcerError(Exception):
    """An action cannot be applied (precondition or bad parameters)."""


def _tolerant(cmd):
    """Commands the recipes expect to fail when the object is absent (2>/dev/null)."""
    return cmd[:3] in (["tc", "qdisc", "del"], ["ip", "link", "add"]) or \
        cmd[:2] == ["ip", "route"] and cmd[2] == "flush"


class Enforcer:
    def __init__(self, cfg, shell, log, caps=None):
        self.cfg = cfg
        self.shell = shell
        self.log = log
        self.ctinfo = True if caps is None else bool(caps.ctinfo)
        self.nft_destroy = True if caps is None else bool(caps.nft_destroy)
        self.fallback = False          # nft fallback rules in use (PATH disabled)
        self.path_ready = False
        self.is_setup = False
        self.rates = {}                # (wan name, "up"|"down") -> applied kbit
        self.active = {}               # action id -> Action
        self.last_marks_script = ""
        self.last_script = ""          # last nft script applied (for tests/debug)

    # ---- helpers -------------------------------------------------------
    def _wan(self, name):
        for w in self.cfg.wans:
            if w.name == name:
                return w
        raise EnforcerError(f"unknown wan: {name!r}")

    def _iface(self, wan, direction):
        if direction == "up":
            return validate.iface(wan.iface)
        if direction == "down":
            return C._ifb(wan)
        raise EnforcerError(f"invalid direction: {direction!r}")

    def _static(self, wan, direction):
        up, down = C._rates(wan)
        return up if direction == "up" else down

    def _run(self, cmds, tolerant=False):
        for c in cmds:
            self.shell.run(c, check=not (tolerant or _tolerant(c)))

    @staticmethod
    def _is_refresh(cmds):
        return len(cmds) >= 2 and all(c[0] == "nft" and c[2] == "element" for c in cmds)

    def _run_nft_batch(self, cmds):
        """Run nft commands as one `nft -f` file (one kernel transaction): a failed `add`
        leaves the old element in place instead of a destroyed one."""
        fd, path = tempfile.mkstemp(prefix="laglens-", suffix=".nft")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write("\n".join(" ".join(c[1:]) for c in cmds) + "\n")
            self.shell.run(C.NFT_APPLY[:2] + [path], check=True)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    def _undo_quiet(self, cmds):
        for c in cmds:
            try:
                self.shell.run(c, check=False)
            except Exception as e:  # undo must run every command
                self.log.write("error", where="enforcer.undo", message=str(e))

    def _nft_script(self, fallback):
        script = C.nft_table(self.cfg.lan_iface, fallback=fallback)
        self.last_script = script
        fd, path = tempfile.mkstemp(prefix="laglens-", suffix=".nft")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(script)
            self.shell.run(C.NFT_APPLY[:2] + [path], check=True)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    # ---- setup ---------------------------------------------------------
    def setup(self):
        for wan in self.cfg.wans:
            self._setup_cake(wan)
        self._setup_nft()
        if len(self.cfg.wans) > 1 and not self.fallback and self.cfg.wans[1].gateway:
            wan2 = self.cfg.wans[1]
            cmds, undo = C.path_setup(wan2, wan2.gateway)
            try:
                self._run(cmds)
            except ShellError:
                self._undo_quiet(undo)
                raise
            self.path_ready = True
        for wan in self.cfg.wans:
            up, down = C._rates(wan)
            self.rates[(wan.name, "up")] = up
            self.rates[(wan.name, "down")] = down
        self.is_setup = True
        self.log.write("enforce", op="setup", ctinfo=self.ctinfo, fallback=self.fallback,
                       path=self.path_ready)

    def _setup_cake(self, wan):
        if self.ctinfo:
            cmds, undo = C.cake_setup(wan, self.cfg.lan_iface, True)
            try:
                self._run(cmds)
                return
            except ShellError as e:
                self._undo_quiet(undo)
                self.ctinfo = False
                self.log.write("error", where="enforcer.setup",
                               message=f"ctinfo ingress failed, retrying without DSCP restore: {e}")
        cmds, undo = C.cake_setup(wan, self.cfg.lan_iface, False)
        try:
            self._run(cmds)
        except ShellError:
            self._undo_quiet(undo)
            raise

    def _setup_nft(self):
        self.shell.run(list(C.NFT_DELETE_TABLE), check=False)  # stale table of ours
        try:
            self._nft_script(False)
            return
        except ShellError as e:
            self.log.write("error", where="enforcer.setup",
                           message=f"nft rules rejected, using fallback rules: {e}")
        self.shell.run(list(C.NFT_DELETE_TABLE), check=False)
        self.fallback = True
        try:
            self._nft_script(True)
        except ShellError:
            self.shell.run(list(C.NFT_DELETE_TABLE), check=False)
            raise

    # ---- rate ----------------------------------------------------------
    def set_rate(self, wan, direction, kbit):
        w = self._wan(wan)
        iface = self._iface(w, direction)
        floor = int(self._static(w, direction) / w.shape_frac * w.min_frac)
        line = w.up_kbit if direction == "up" else w.down_kbit
        if isinstance(kbit, bool) or not isinstance(kbit, int) or not max(floor, 1) <= kbit <= line:
            raise EnforcerError(f"rate {kbit!r} outside [{floor}, {line}] kbit for {wan} {direction}")
        old = self.rates.get((wan, direction), self._static(w, direction))
        cmds, _ = C.cake_rate(iface, kbit, old)
        self._run(cmds)
        self.rates[(wan, direction)] = kbit
        self.log.write("rate", wan=wan, dir=direction, old_kbit=old, new_kbit=kbit, source="estimator")
        return old

    # ---- marks ---------------------------------------------------------
    def _mark_cmds(self, cls, ip, proto, port, family):
        if cls not in MARK_CLASSES:
            raise EnforcerError(f"invalid class for mark: {cls!r}")
        if family not in (4, 6):
            raise EnforcerError(f"invalid family: {family!r}")
        if isinstance(port, bool) or not isinstance(port, int):
            raise EnforcerError(f"invalid port: {port!r}")
        return C.nft_refresh(f"{cls}{family}", f"{ip} . {proto} . {port}", MARK_TTL_S,
                             self.nft_destroy)

    def mark_flows(self, flows):
        """Refresh classifier marks (60 s timeout) with one `nft -f` per call.

        Each flow emits `destroy element` then `add element ... timeout 60s` (atomic refresh).

        Every element is validated first (a bad flow is logged and skipped); the valid
        ones go into one temp script. Returns the number of flows marked."""
        lines = []
        n = 0
        for f in flows:
            if f.cls not in MARK_CLASSES or f.abstained:
                continue
            try:
                cmds, _ = self._mark_cmds(f.cls, f.lan_ip, f.proto, f.lan_port, f.family)
                lines.extend(" ".join(c[1:]) for c in cmds)
                n += 1
            except (ValueError, EnforcerError) as e:
                self.log.write("error", where="enforcer.mark_flows", message=f"{f.key}: {e}")
        self.last_marks_script = "\n".join(lines) + "\n" if lines else ""
        if not lines:
            return 0
        fd, path = tempfile.mkstemp(prefix="laglens-", suffix=".nft")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(self.last_marks_script)
            self.shell.run(C.NFT_APPLY[:2] + [path], check=True)
        except ShellError as e:
            self.log.write("error", where="enforcer.mark_flows", message=f"batch of {n}: {e}")
            return 0
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
        return n

    # ---- apply / undo --------------------------------------------------
    def _build(self, a):
        p = a.params
        k = a.kind
        if k == ActionKind.RATE_CUT:
            w = self._wan(p["wan"])
            d = p["dir"]
            iface = self._iface(w, d)
            kbit = p["kbit"]
            old = self.rates.get((w.name, d), self._static(w, d))
            floor = int(self._static(w, d) / w.shape_frac * w.min_frac)
            line = w.up_kbit if d == "up" else w.down_kbit
            if isinstance(kbit, bool) or not isinstance(kbit, int) or not max(floor, 1) <= kbit <= line:
                raise EnforcerError(f"rate {kbit!r} outside [{floor}, {line}] kbit")
            cmds, undo = C.cake_rate(iface, kbit, old)
            return cmds, undo, {"wan": w.name, "dir": d, "kbit": old}
        if k in (ActionKind.HOST_BULK, ActionKind.BOOST, ActionKind.PATH):
            ip = validate.ip(p["ip"])
            fam = "6" if ":" in ip else "4"
            if k == ActionKind.HOST_BULK:
                name, timeout = "bulkhost", int(a.ttl_s) or None
            elif k == ActionKind.BOOST:
                name, timeout = "boost", validate.minutes(p["minutes"]) * 60
            else:
                if self.fallback or not self.path_ready:
                    raise EnforcerError("PATH unavailable (nft fallback or no second WAN)")
                name, timeout = "path2_", int(a.ttl_s) or None
            if timeout is None:
                cmds, undo = C.nft_add(name + fam, ip)
            else:
                cmds, undo = C.nft_refresh(name + fam, ip, timeout, self.nft_destroy)
            return cmds, undo, {}
        if k == ActionKind.AIRTIME:
            wl = self.cfg.wifi
            if not wl.iface:
                raise EnforcerError("no Wi-Fi interface configured")
            cmds, undo = C.airtime(wl.iface, p["mac"], p["weight"], wl.default_weight)
            return cmds, undo, {}
        if k == ActionKind.MARK:
            cmds, undo = self._mark_cmds(p["cls"], p["ip"], p["proto"], p["port"], p["family"])
            return cmds, undo, {}
        raise EnforcerError(f"unknown action kind: {k!r}")

    def apply(self, a):
        cmds, undo, extra = self._build(a)
        a.undo = dict(extra, cmds=undo)
        refresh = self._is_refresh(cmds)
        try:
            if refresh:
                self._run_nft_batch(cmds)
            else:
                self._run(cmds)
        except ShellError as e:
            if not refresh:   # a failed nft -f batch changed nothing; undo would delete the old element
                self._undo_quiet(undo)
            self.log.write("error", where="enforcer.apply", message=f"{a.id} {a.kind.value}: {e}")
            raise
        if a.kind == ActionKind.RATE_CUT:
            w, d, new = a.params["wan"], a.params["dir"], a.params["kbit"]
            self.rates[(w, d)] = new
            self.log.write("rate", wan=w, dir=d, old_kbit=a.undo["kbit"], new_kbit=new,
                           source="policy", action_id=a.id)
        if a.kind != ActionKind.MARK:
            self.active[a.id] = a

    def undo(self, a):
        cmds = (a.undo or {}).get("cmds")
        if cmds is None:
            raise EnforcerError(f"action {a.id} has no undo (never applied)")
        self._undo_quiet(cmds)
        if a.kind == ActionKind.RATE_CUT:
            w, d, back = a.undo["wan"], a.undo["dir"], a.undo["kbit"]
            cur = self.rates.get((w, d))
            self.rates[(w, d)] = back
            self.log.write("rate", wan=w, dir=d, old_kbit=cur, new_kbit=back,
                           source="rollback", action_id=a.id)
        self.active.pop(a.id, None)

    # ---- safe mode / reset ---------------------------------------------
    def safe_mode(self):
        cmds, _ = C.safe_mode(self.cfg)
        self._undo_quiet(cmds)
        for wan in self.cfg.wans:
            up, down = C._rates(wan)
            self.rates[(wan.name, "up")] = up
            self.rates[(wan.name, "down")] = down
        self.active.clear()
        self.path_ready = False

    def reset(self):
        cmds, _ = C.reset(self.cfg)
        self._undo_quiet(cmds)
        self.active.clear()
        self.rates.clear()
        self.path_ready = False
        self.is_setup = False
