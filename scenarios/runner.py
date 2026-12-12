"""ONE scenario runner for the EMULATED lab and the REAL HOME runs (spec 06 task 1).

A scenario is a JSON file (schema: scenarios/README.md) with ordered steps:
reset, set_arm, idle_probe, start_load, inject, probe, stop, collect, summarize.
The runner owns ordering, timing of injections, ground-truth timestamps, the
manifest, labels, the VM-gate rule and the mobile-data budget. An Executor does
the actual work, so the same runner drives a netns lab (LabExecutor), a real home
(HomeExecutor) or a fake (tests).

Output (docs/02 section 9, split by label per docs/04 section 1):
  <results>/<date>/<emulated|real_home>/<scenario>/<arm>/run<k>/
      manifest.txt events.jsonl summary.json idle_rtt.txt load_rtt.txt ...

Usage:
  python3 -m scenarios.runner scenarios/S1.json --env lab --arm none --run 1 \
      --results results --seed 1                       (Linux, root, testbed up)
  python3 -m scenarios.runner scenarios/S1.json --env home --arm laglens --run 1 \
      --results results --seed 1 --sim jio --wan-iface usb0 --server 192.0.2.10
"""
import argparse
import datetime as _dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

OPS = ("reset", "set_arm", "idle_probe", "start_load", "inject", "probe",
       "stop", "collect", "summarize")
ARMS = ("none", "static", "autorate", "laglens", "none-AA")
ENVS = ("lab", "home")
LABELS = {"lab": "EMULATED", "home": "REAL HOME"}
LABEL_DIRS = {"lab": "emulated", "home": "real_home"}
_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
_NEEDS_SECONDS = ("idle_probe", "probe", "start_load")
_GATE_RE = re.compile(r"^\s*(?:gate|result|vm_gate)?\s*[:=]?\s*(pass|passed)\s*$", re.I | re.M)
_GATE_FAIL_RE = re.compile(r"\bfail(ed)?\b", re.I)


class RunnerError(Exception):
    """The run is refused or a step failed."""


# ---------------------------------------------------------------- schema

def validate_scenario(sc: dict) -> dict:
    """Check a scenario dict; return it. Raise RunnerError with the reason."""
    if not isinstance(sc, dict):
        raise RunnerError("scenario must be a JSON object")
    name = sc.get("name")
    if not isinstance(name, str) or not _NAME_RE.match(name):
        raise RunnerError(f"scenario name invalid: {name!r}")
    envs = sc.get("envs", list(ENVS))
    if not isinstance(envs, list) or not envs or any(e not in ENVS for e in envs):
        raise RunnerError(f"{name}: envs must be a non-empty list of {ENVS}")
    if sc.get("wan", "any") not in ("any", "fibre", "sim"):
        raise RunnerError(f"{name}: wan must be any|fibre|sim")
    steps = sc.get("steps")
    if not isinstance(steps, list) or not steps:
        raise RunnerError(f"{name}: steps must be a non-empty list")
    for i, st in enumerate(steps):
        where = f"{name} step {i}"
        if not isinstance(st, dict) or st.get("op") not in OPS:
            raise RunnerError(f"{where}: op must be one of {OPS}")
        op = st["op"]
        if op in _NEEDS_SECONDS:
            s = st.get("seconds")
            if isinstance(s, bool) or not isinstance(s, (int, float)) or s <= 0:
                raise RunnerError(f"{where}: {op} needs seconds > 0")
        if op == "inject":
            if not isinstance(st.get("action"), str) or not st["action"]:
                raise RunnerError(f"{where}: inject needs an action")
            at = st.get("at_s")
            if at is not None and (isinstance(at, bool) or not isinstance(at, (int, float))
                                   or at < 0):
                raise RunnerError(f"{where}: at_s must be a number >= 0")
        for key in ("out", "name"):
            if key in st and (not isinstance(st[key], str) or not _NAME_RE.match(st[key])):
                raise RunnerError(f"{where}: {key} must be a plain file/name token")
    return sc


def load_scenario(path) -> dict:
    try:
        sc = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise RunnerError(f"cannot read scenario {path}: {e}") from e
    return validate_scenario(sc)


# ---------------------------------------------------------------- gate and paths

def vm_gate_passed(day_dir) -> bool:
    """True if <day_dir>/vm_gate.txt records a pass (a line 'gate: PASS' or 'PASS').
    vm_gate.sh appends one block per run (each starts with '# vm_gate.sh'); only the last
    block counts. Any line with FAIL in it, or a missing file, means not passed (D14)."""
    p = Path(day_dir) / "vm_gate.txt"
    try:
        text = p.read_text()
    except OSError:
        return False
    text = re.split(r"(?m)^# vm_gate\.sh", text)[-1]
    return bool(_GATE_RE.search(text)) and not _GATE_FAIL_RE.search(text)


def run_dir(results, date, env, scenario, arm, run_k) -> Path:
    return (Path(results) / date / LABEL_DIRS[env] / scenario / arm / f"run{int(run_k)}")


DAEMON_MARGIN_S = 30    # the laglens daemon runs this long after the last scenario step


def scenario_seconds(steps):
    """Upper bound of the scenario length: the sum of every step's `seconds`
    (loads run beside the probe, so this overshoots a little, which is intended)."""
    return int(sum(float(s.get("seconds", 0) or 0) for s in steps))


# ---------------------------------------------------------------- executors

class Context:
    """What an executor sees for one run."""

    def __init__(self, scenario, env, arm, run_k, outdir, seed, label, params):
        self.scenario, self.env, self.arm, self.run_k = scenario, env, arm, run_k
        self.outdir, self.seed, self.label, self.params = Path(outdir), seed, label, params
        self.failed = False     # set by run() before cleanup() when the run failed


class Executor:
    """Interface. Each method does one step and may return a dict stored in events.jsonl.
    The base class does nothing, so a fake only overrides what it records."""

    def reset(self, ctx, step): return None
    def set_arm(self, ctx, step): return None
    def idle_probe(self, ctx, step): return None
    def start_load(self, ctx, step): return None
    def inject(self, ctx, step): return None
    def probe(self, ctx, step): return None
    def stop(self, ctx, step): return None
    def collect(self, ctx, step): return None
    def cleanup(self, ctx): return None     # always called once at the end of run()
    def summarize(self, ctx, step): return None

    def versions(self) -> dict:
        return {"python": platform.python_version()}

    def impairments(self, ctx) -> list:
        return []


# tool, version argv. tc takes -V and irtt takes the subcommand `version`; neither takes --version.
TOOL_VERSION_ARGV = (("iperf3", ["--version"]), ("irtt", ["version"]), ("tc", ["-V"]))
EXTRA_PATH = "/usr/sbin:/sbin:/usr/local/sbin:/usr/local/bin"  # sudo often drops these from PATH


def _sh(argv, **kw):
    return subprocess.run(argv, check=True, capture_output=True, text=True, **kw)


_RTT_RE = re.compile(r"time=([0-9.]+) ms")
# `ping -D` lines: [1765540000.123456] 64 bytes from ...: icmp_seq=7 ttl=63 time=10.5 ms
_TS_RE = re.compile(r"^\[(\d+(?:\.\d+)?)\].*?icmp_seq=(\d+).*?time=([0-9.]+) ms", re.M)


class LabExecutor(Executor):
    """EMULATED: namespaces from lab/testbed.sh (ll-cli, ll-rtr, ll-isp, ll-srv). Needs root."""

    ARM_MODE = {"none": "none", "none-AA": "none", "static": "cake", "laglens": "laglens"}
    LOAD_KINDS = ("iperf3_download", "iperf3_upload", "tv_dash", "game_udp")
    INJECT_ACTIONS = ("step_rate", "netem_delay", "bulk_upload")  # not move_bulk_wan2
    DECISIONS = "results/live/decisions.jsonl"   # log_path of configs/lab.json
    TV_PORT0 = 5211     # one iperf3 server port per TV (5211..)
    UPLOAD_PORT = 5202  # HOME_UPLOADER upload server

    def __init__(self, repo=None, popen=subprocess.Popen, run=_sh, srv=None,
                 sleep=time.sleep, settle_s=0.5):
        self.repo = Path(repo or Path(__file__).resolve().parent.parent)
        self.testbed = str(self.repo / "lab" / "testbed.sh")
        # LL_SRV overrides the server address (IPv6 S1 run: LL_SRV=fd00:3::2)
        self.popen, self.run = popen, run
        self.srv = srv or os.environ.get("LL_SRV", "10.0.3.2")
        self.sleep, self.settle_s = sleep, settle_s
        self._loads, self._servers, self._finish = [], [], []
        self._arm_t0 = None

    def _cli(self, argv):
        return ["ip", "netns", "exec", "ll-cli"] + argv

    def reset(self, ctx, step):
        self.stop(ctx, step)
        self.run([self.testbed, "down"])
        self.run([self.testbed, "up"])

    def set_arm(self, ctx, step):
        mode = self.ARM_MODE.get(ctx.arm)
        if mode is None:
            raise RunnerError(f"arm {ctx.arm} is not available in the lab testbed")
        argv = [self.testbed, "arm", mode, str(ctx.outdir)]
        if mode == "laglens":
            # the daemon must outlive the whole scenario: step seconds plus a margin
            argv.append(str(scenario_seconds(ctx.params.get("steps", [])) + DAEMON_MARGIN_S))
            self._arm_t0 = time.time()      # decisions before this belong to an earlier run
        self.run(argv)

    def _ping(self, seconds, out):
        argv = self._cli(["ping", "-n", "-D", "-i", "0.02", "-w", str(int(seconds)), self.srv])
        start = time.time()
        p = self.run(argv)
        rtts = _RTT_RE.findall(p.stdout)
        Path(out).write_text("".join(r + "\n" for r in rtts))
        # per-reply receive time, so analysis does not have to guess time from the sample index
        # (lost probes and ping's real spacing make index-time drift)
        out = Path(out)
        ts = [f"{t} {seq} {rtt}" for t, seq, rtt in _TS_RE.findall(p.stdout)]
        out.with_name(out.stem + "_ts" + out.suffix).write_text(
            f"# start_epoch={start}\n" + "".join(x + "\n" for x in ts))
        return {"samples": len(rtts)}

    def idle_probe(self, ctx, step):
        return self._ping(step["seconds"], ctx.outdir / step.get("out", "idle_rtt.txt"))

    def probe(self, ctx, step):
        return self._ping(step["seconds"], ctx.outdir / step.get("out", "load_rtt.txt"))

    def _server(self, port):
        """Extra iperf3 server in ll-srv (the testbed one is single-test, port 5201)."""
        self._servers.append(self.popen(
            ["ip", "netns", "exec", "ll-srv", "iperf3", "-s", "-p", str(int(port))],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        self.sleep(self.settle_s)

    def start_load(self, ctx, step):
        kind = step.get("kind", "iperf3_download")
        if kind not in self.LOAD_KINDS:
            raise RunnerError(f"lab executor cannot start load kind {kind!r}")
        if kind == "tv_dash":
            return self._tv_dash(ctx, step)
        if kind == "game_udp":
            return self._game_udp(ctx, step)
        argv = self._cli(["iperf3", "-c", self.srv, "-P", str(int(step.get("streams", 4))),
                          "-t", str(int(step["seconds"])), "-J"])
        if kind == "iperf3_download":
            argv.append("-R")
        out = open(ctx.outdir / step.get("out", "download.json"), "w")
        self._loads.append((self.popen(argv, stdout=out, stderr=subprocess.DEVNULL), out))

    def _tv_dash(self, ctx, step):
        """Each TV namespace pulls a chunk (iperf3 -R -n <chunk_mb>M) then sleeps every_s,
        on its own server port (the iperf3 server runs one test at a time)."""
        tvs = step.get("clients", ["tv1", "tv2", "tv3"])
        base = self.TV_PORT0
        loop = ('end=$((SECONDS+$1)); while (( SECONDS < end )); do '
                'iperf3 -c "$2" -p "$3" -R -n "$4"M -J || true; sleep "$5"; done')
        out_name = step.get("out", "tv_goodput.json")
        raws = {}
        for i, tv in enumerate(tvs):
            if not isinstance(tv, str) or not re.match(r"^[a-z0-9]{1,10}$", tv):
                raise RunnerError(f"bad tv client name {tv!r}")
            self._server(base + i)
            raw = ctx.outdir / f"{Path(out_name).stem}_{tv}.raw"
            fh = open(raw, "w")
            argv = ["ip", "netns", "exec", f"ll-{tv}", "bash", "-c", loop, "_",
                    str(int(step["seconds"])), self.srv, str(base + i),
                    str(int(step.get("chunk_mb", 4))), str(int(step.get("every_s", 4)))]
            self._loads.append((self.popen(argv, stdout=fh, stderr=subprocess.DEVNULL), fh))
            raws[tv] = raw
        self._finish.append(lambda: self._write_tv_goodput(ctx.outdir / out_name, raws))

    @staticmethod
    def _write_tv_goodput(path, raws):
        """tv_goodput.json: {tv: mean Mbps per chunk} (analysis/summarize_matrix.py, Jain)."""
        from laglens.parsers.iperf3 import parse_iperf3_goodput_mbps
        dec, res = json.JSONDecoder(), {}
        for tv, raw in raws.items():
            try:
                text = Path(raw).read_text()
            except OSError:
                continue
            vals, i = [], 0
            while True:
                i = text.find("{", i)
                if i < 0:
                    break
                try:
                    obj, i = dec.raw_decode(text, i)
                except ValueError:
                    break
                g = parse_iperf3_goodput_mbps(json.dumps(obj))
                if g is not None:
                    vals.append(g)
            if vals:
                res[tv] = round(sum(vals) / len(vals), 3)
        if not res:
            raise RunnerError("tv_dash produced no completed chunks")
        Path(path).write_text(json.dumps(res, indent=2))

    def _game_udp(self, ctx, step):
        """Game client pings the server at `pps` with `bytes` bytes on the wire; the RTTs
        go to game_rtt.txt (one per line) when the load is stopped."""
        pps = max(1, int(step.get("pps", 60)))
        size = max(0, int(step.get("bytes", 100)) - 28)  # minus IP + ICMP headers
        client = step.get("client", "game")
        if not isinstance(client, str) or not re.match(r"^[a-z0-9]{1,10}$", client):
            raise RunnerError(f"bad game client name {client!r}")
        out = ctx.outdir / step.get("out", "game_rtt.txt")
        raw = out.with_name(out.name + ".raw")
        fh = open(raw, "w")
        argv = ["ip", "netns", "exec", f"ll-{client}", "ping", "-n", "-i", f"{1.0 / pps:.4f}",
                "-s", str(size), "-w", str(int(step["seconds"])), self.srv]
        self._loads.append((self.popen(argv, stdout=fh, stderr=subprocess.DEVNULL), fh))

        def finish():
            rtts = _RTT_RE.findall(raw.read_text())
            if not rtts:
                raise RunnerError("game_udp got no replies")
            out.write_text("".join(r + "\n" for r in rtts))
        self._finish.append(finish)

    def inject(self, ctx, step):
        act = step["action"]
        if act not in self.INJECT_ACTIONS:
            extra = " (S5 star: needs policy routing to WAN-2, not in the lab)" \
                if act == "move_bulk_wan2" else ""
            raise RunnerError(f"lab executor cannot inject {act!r}{extra}")
        if act == "step_rate":
            self.run([self.testbed, "step", str(step["rate"])])
        elif act == "netem_delay":
            self.run(["tc", "-n", "ll-isp", "qdisc", "change", "dev", "i1", "root",
                      "netem", "delay", str(step["delay"])])
        elif act == "bulk_upload":  # HOME_UPLOADER: one LAN host uploads in the background
            ns = step.get("ns", "ll-cli")
            if not isinstance(ns, str) or not re.match(r"^ll-[a-z0-9]{1,10}$", ns):
                raise RunnerError(f"bad namespace {ns!r}")
            self._server(self.UPLOAD_PORT)
            argv = ["ip", "netns", "exec", ns, "iperf3", "-c", self.srv, "-p",
                    str(self.UPLOAD_PORT), "-P", str(int(step.get("streams", 4))),
                    "-t", str(int(step["seconds"])), "-J"]
            out = open(ctx.outdir / step.get("out", "upload.json"), "w")
            self._loads.append((self.popen(argv, stdout=out, stderr=subprocess.DEVNULL), out))

    def stop(self, ctx, step):
        bad = []
        for proc, fh in self._loads:
            try:
                rc = proc.wait(timeout=float(step.get("grace_s", 15)) if step else 15)
                if rc not in (0, None):
                    bad.append(f"load {getattr(fh, 'name', '?')} exited {rc}")
            except Exception:
                proc.terminate()
                bad.append(f"load {getattr(fh, 'name', '?')} did not finish in time")
            fh.close()
        self._loads = []
        for srv in self._servers:
            try:
                srv.terminate()
            except Exception:
                pass
        self._servers = []
        finish, self._finish = self._finish, []
        for f in finish:
            f()
        if bad:     # a failed load generator invalidates the run; do not swallow it
            raise RunnerError("background load failed: " + "; ".join(bad))

    def collect(self, ctx, step):
        (ctx.outdir / "qdisc_after.txt").write_text(
            self.run(["tc", "-n", "ll-rtr", "-s", "qdisc", "show"]).stdout)
        if ctx.arm == "laglens" and self._arm_t0 is not None:
            try:
                self._check_daemon_alive(ctx)
                self._collect_decisions(ctx)
            finally:
                self._disarm(ctx)

    def _check_daemon_alive(self, ctx):
        """A daemon killed without a `stop` event (OOM, kill -9) leaves no trace in the log."""
        try:
            self.run([self.testbed, "alive", str(ctx.outdir)])
        except (OSError, subprocess.CalledProcessError) as e:
            raise RunnerError("laglens daemon is not running at the end of the scenario "
                              "(see daemon.log); the arm is not valid") from e

    def cleanup(self, ctx):
        for proc, fh in self._loads:        # loads/servers still running after a failure
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                fh.close()
            except Exception:
                pass
        self._loads = []
        for srv in self._servers:
            try:
                srv.terminate()
            except Exception:
                pass
        self._servers = []
        self._disarm(ctx)
        if ctx.failed:      # undo partial router config; result dirs are never touched
            try:
                self.run([self.testbed, "clear"])
            except (OSError, subprocess.CalledProcessError):
                pass

    def _disarm(self, ctx):
        """Stop the daemon so it cannot touch the next cell. Best effort."""
        if ctx.arm == "laglens" and self._arm_t0 is not None:
            try:
                self.run([self.testbed, "disarm", str(ctx.outdir)])
            except (OSError, subprocess.CalledProcessError):
                pass

    def _collect_decisions(self, ctx):
        """Copy this run's slice of the decision log; fail if the daemon stopped early."""
        src = self.repo / self.DECISIONS
        kept = []
        try:
            with src.open(encoding="utf-8") as f:
                for line in f:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(e, dict) and isinstance(e.get("ts"), (int, float)) \
                            and e["ts"] >= self._arm_t0:
                        kept.append(line.rstrip("\n"))
        except OSError as e:
            raise RunnerError(f"laglens arm: cannot read the decision log {src}: {e}") from e
        (ctx.outdir / "decisions.jsonl").write_text("".join(k + "\n" for k in kept))
        if any(json.loads(k).get("type") == "stop" for k in kept):
            raise RunnerError("laglens daemon stopped before the scenario ended "
                              "(see decisions.jsonl and daemon.log); the arm is not valid")

    def summarize(self, ctx, step):
        self.run([sys.executable, "-I", str(self.repo / "lab" / "summarize.py"),
                  str(ctx.outdir)])

    def versions(self):
        v = super().versions()
        v["kernel"] = platform.release()
        for tool, flag in TOOL_VERSION_ARGV:
            v[tool] = self._tool_version(tool, flag)
        return v

    def _tool_version(self, tool, argv):
        """First line of the tool's version output, or "not installed" only if it is not found.

        tc and irtt do not take --version (tc -V, irtt version), and tc lives in /usr/sbin,
        which is not on a sudo PATH. A tool that exists but prints nothing useful is
        reported as "unknown", never as "not installed"."""
        exe = shutil.which(tool, path=os.environ.get("PATH", "") + os.pathsep + EXTRA_PATH) \
            or shutil.which(tool)
        if exe is None:
            return "not installed"
        try:
            r = self.run([exe] + argv)
        except (OSError, subprocess.CalledProcessError):
            return "unknown"
        text = ((getattr(r, "stdout", "") or "") + "\n" + (getattr(r, "stderr", "") or ""))
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        return lines[0] if lines else "unknown"

    def impairments(self, ctx):
        p = ctx.params
        return [f"isp line down={p.get('down', '100mbit')} up={p.get('up', '20mbit')}",
                f"base_delay={p.get('base_delay', '10ms')}"]


class HomeExecutor(Executor):
    """REAL HOME: the gateway is this machine; client roles are run by people with the
    scripts in clients/. The executor prints the exact command and waits for Enter.
    Gateway-side arms use the laglens CLI."""

    def __init__(self, server, config="configs/home_pc.local.json", prompt=input,
                 say=print, popen=subprocess.Popen, run=_sh):
        self.server, self.config = server, config
        self.prompt, self.say, self.popen, self.run = prompt, say, popen, run
        self._daemon = None

    def _ask(self, msg):
        self.say(msg)
        self.prompt("Press Enter when done > ")

    def reset(self, ctx, step):
        self.run([sys.executable, "-m", "laglens", "--config", self.config, "--reset"])

    def set_arm(self, ctx, step):
        if ctx.arm in ("none", "none-AA"):
            return None
        if ctx.arm == "static":
            return self._static_arm()
        if ctx.arm != "laglens":
            raise RunnerError(f"arm {ctx.arm} is not supported in the home runner")
        secs = scenario_seconds(ctx.params.get("steps", [])) + DAEMON_MARGIN_S
        self._daemon = self.popen([sys.executable, "-m", "laglens", "--config", self.config,
                                   "--no-dashboard", "--seconds", str(secs)])
        time.sleep(5)

    def _static_arm(self):
        """Plain CAKE at the same start rate as LagLens (shape_frac x line), no control.
        The commands come from the same builder the daemon uses; the operator runs them."""
        import shlex
        from laglens.core import config as cfgmod
        from laglens.net import commands as C
        try:
            cfg = cfgmod.load(self.config)
        except (OSError, ValueError) as e:
            raise RunnerError(f"static arm needs a readable config ({self.config}): {e}") from e
        lines, undo = [], []
        for w in cfg.wans:
            cmds, u = C.cake_setup(w, cfg.lan_iface, False)
            lines += [shlex.join(c) for c in cmds]
            undo += [shlex.join(c) for c in u]
        self.say("[operator] STATIC arm: run these as root on the gateway (plain CAKE, no LagLens)")
        for ln in lines:
            self.say("  " + ln)
        self.say("  when this run is over, remove it with:")
        for ln in undo:
            self.say("  " + ln)
        self.prompt("Press Enter when the static CAKE is in place > ")

    def idle_probe(self, ctx, step):
        self._ask(f"[call client] run: clients/role_call.sh {self.server} {int(step['seconds'])}"
                  f" (idle). Copy call_rtt.txt to {ctx.outdir / step.get('out', 'idle_rtt.txt')}")

    def probe(self, ctx, step):
        self._ask(f"[call client] run: clients/role_call.sh {self.server} {int(step['seconds'])}"
                  f" (under load). Copy call_rtt.txt to {ctx.outdir / step.get('out', 'load_rtt.txt')}")

    def start_load(self, ctx, step):
        cap = step.get("bitrate_mbps")
        self.say("[download client] start: " + (f"RATE={int(cap)}M " if cap else "")
                 + f"clients/role_download.sh {self.server} {int(step['seconds'])} (do not wait)")

    def inject(self, ctx, step):
        self.say(f"[operator] inject now: {step['action']} {step.get('detail', '')}")

    def stop(self, ctx, step):
        if step.get("budget_abort"):
            self.say("[operator] STOP the client load NOW (Ctrl-C clients/role_download.sh, "
                     "or kill iperf3/curl): the mobile-data budget is used up")
        if self._daemon is not None:
            self._daemon.terminate()
            self._daemon = None

    def versions(self):
        v = super().versions()
        v["kernel"] = platform.release()
        return v


# ---------------------------------------------------------------- the runner

class _Injector(threading.Thread):
    """Fires `inject` steps with at_s relative to the first load, records ground truth."""

    def __init__(self, items, fire, clock, sleep, t0):
        super().__init__(daemon=True)
        self.items, self.fire, self.clock, self.sleep, self.t0 = items, fire, clock, sleep, t0
        self.error = None
        self.unfired = []
        self._halt = threading.Event()

    def halt(self):
        self._halt.set()

    def run(self):
        try:
            todo = sorted(self.items, key=lambda x: x[0])
            for n, (at, st) in enumerate(todo):
                while not self._halt.is_set() and self.clock() - self.t0 < at:
                    self.sleep(min(0.05, max(0.0, at - (self.clock() - self.t0))))
                if self.clock() - self.t0 < at:  # halted early: this and later ones are late
                    self.unfired = [a for a, _ in todo[n:]]
                    return
                self.fire(st, at)
        except Exception as e:  # reported by the runner at join time
            self.error = e


def _kv(d):
    return "".join(f"{k}={v}\n" for k, v in d.items())


def run(scenario, env, arm, run_k, outdir, seed=0, executor=None, day_dir=None,
        budget=None, sim=None, wan_iface=None, clock=time.time, sleep=time.sleep,
        date=None, params=None) -> dict:
    """Execute one scenario run. Returns {'outdir', 'label', 'events', 'status'}.

    scenario: path or dict. env: lab|home. For home, day_dir (results/<date>) must hold a
    passing vm_gate.txt, and a SIM run needs `budget` (DataBudget), `sim` and `wan_iface`.
    """
    sc = validate_scenario(scenario) if isinstance(scenario, dict) else load_scenario(scenario)
    if env not in ENVS:
        raise RunnerError(f"env must be one of {ENVS}")
    if arm not in ARMS:
        raise RunnerError(f"arm must be one of {ARMS}")
    if env not in sc.get("envs", list(ENVS)):
        raise RunnerError(f"{sc['name']} is not allowed in env {env}")
    label = LABELS[env]
    if env == "home":
        if day_dir is None or not vm_gate_passed(day_dir):
            raise RunnerError("REAL HOME refused: results/<date>/vm_gate.txt does not show "
                              "the VM gate passed (D14). Run EMULATED instead.")
        if sc.get("wan") == "fibre" and sim:
            raise RunnerError(f"{sc['name']} is tagged wan=fibre: run it on fibre or in the "
                              "EMULATED lab, not on a SIM (D17)")
    if executor is None:
        raise RunnerError("an executor is required")

    meter = None
    if env == "home" and sim:
        from scenarios import data_budget
        if budget is None or not wan_iface:
            raise RunnerError("a SIM run needs a DataBudget and wan_iface")
        for st in sc["steps"]:      # the client RATE cap is the only thing that limits a SIM load
            if st["op"] == "start_load" and not st.get("bitrate_mbps"):
                raise RunnerError("a SIM run needs bitrate_mbps on every start_load step "
                                  "(it becomes the client RATE cap)")
        planned = data_budget.estimate_planned_mb(sc, sim=True)
        run_id = f"{sc['name']}-{arm}-run{int(run_k)}"
        try:
            meter = budget.begin(sim, run_id, wan_iface, planned)
        except data_budget.DataBudgetError as e:
            raise RunnerError(str(e)) from e

    out = Path(outdir)
    if (out / "manifest.txt").exists() or (out.is_dir() and any(out.iterdir())):
        raise RunnerError(f"{out} already holds a run; move it aside to re-run "
                          "(results are never overwritten)")
    out.mkdir(parents=True, exist_ok=True)
    ctx = Context(sc["name"], env, arm, run_k, out, seed, label,
                  dict(params or {}, steps=sc["steps"]))
    events, lock = [], threading.Lock()
    start_wall = _dt.datetime.now().isoformat(timespec="seconds")
    t_run0 = clock()

    def record(kind, step, **extra):
        with lock:
            events.append(dict({"t": round(clock() - t_run0, 3), "event": kind,
                                "op": step.get("op"), "step": step}, **extra))

    status, error = "ok", None
    injector, pending, load_t0 = None, [], None
    aborted = threading.Event()
    watcher_stop = threading.Event()

    def watch():
        while not watcher_stop.is_set():
            if meter.exhausted():
                aborted.set()
                record("budget_abort", {"op": "stop"}, used_mb=round(meter.used_mb(), 3))
                try:
                    executor.stop(ctx, {"op": "stop", "budget_abort": True})
                except Exception:
                    pass
                return
            sleep(1.0)

    def _fire(st, at):
        """Run one timed injection and record its ground-truth timestamp."""
        t_start = round(clock() - t_run0, 3)
        res = executor.inject(ctx, st)
        record("inject", st, at_s=at, t_start=t_start,
               t_end=round(clock() - t_run0, 3), truth=st.get("truth"),
               **({"result": res} if res else {}))

    watcher = None
    try:
        if meter is not None:
            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
        for st in sc["steps"]:
            if aborted.is_set():
                raise RunnerError("run aborted: mobile-data budget used up")
            op = st["op"]
            if op == "inject" and st.get("at_s") is not None:
                pending.append((float(st["at_s"]), st))
                continue
            if op == "start_load" and load_t0 is None:
                load_t0 = clock()
            if op == "probe" and pending and injector is None:
                injector = _Injector(pending, lambda s, at: _fire(s, at), clock, sleep,
                                     load_t0 if load_t0 is not None else clock())
                injector.start()
            record("start", st)
            res = getattr(executor, op)(ctx, st)
            record("end", st, **({"result": res} if res else {}))
            if op == "probe" and injector is not None:  # probe over: settle injections now
                injector.halt()
                injector.join(timeout=10)
            if op == "summarize":
                _set_label(out / "summary.json", label)
        if pending and injector is None:  # injections with no probe step: fire after load
            raise RunnerError("inject with at_s needs a probe step to run during")
    except Exception as e:
        status, error = "failed", str(e)
        try:
            executor.stop(ctx, {"op": "stop"})
        except Exception:
            pass
    finally:
        if injector is not None:
            injector.halt()
            injector.join(timeout=5)
            if injector.error is not None and status == "ok":
                status, error = "failed", f"inject failed: {injector.error}"
            elif injector.unfired and status == "ok":
                status, error = "failed", f"inject at_s={injector.unfired} never fired " \
                                          "(probe ended first)"
        watcher_stop.set()
        if watcher is not None:
            watcher.join(timeout=3)
        ctx.failed = status == "failed"
        try:
            executor.cleanup(ctx)
        except Exception:
            pass
        if aborted.is_set() and status == "ok":
            status, error = "aborted", "mobile-data budget used up"
        usage = None
        if meter is not None:
            usage = budget.finish(meter)
        _write_outputs(out, sc, ctx, executor, events, status, error, start_wall, usage, date)
    if status == "failed":
        raise RunnerError(f"{sc['name']} {arm} run{run_k} failed: {error}")
    return {"outdir": out, "label": label, "events": events, "status": status}


def _set_label(summary_path, label):
    try:
        data = json.loads(Path(summary_path).read_text())
    except (OSError, json.JSONDecodeError):
        return
    data["label"] = label
    Path(summary_path).write_text(json.dumps(data, indent=2))


def _write_outputs(out, sc, ctx, executor, events, status, error, start_wall, usage, date):
    with (out / "events.jsonl").open("w") as f:
        for e in events:
            f.write(json.dumps(e, sort_keys=True, default=str) + "\n")
    try:
        versions = executor.versions()
    except Exception as e:
        versions = {"versions_error": str(e)}
    try:
        imp = executor.impairments(ctx)
    except Exception:
        imp = []
    m = {"scenario": sc["name"], "label": ctx.label, "env": ctx.env, "arm": ctx.arm,
         "run": ctx.run_k, "seed": ctx.seed, "date": date or start_wall[:10],
         "started": start_wall, "status": status}
    if error:
        m["error"] = error
    m["kernel"] = versions.pop("kernel", platform.release())
    for k, v in versions.items():
        m[f"version_{k}"] = v
    for i, c in enumerate(imp):
        m[f"impairment_{i}"] = c
    if usage:
        m["data_sim"], m["data_run_mb"], m["data_cumulative_mb"] = (
            usage["sim"], usage["run_mb"], usage["cumulative_mb"])
    (out / "manifest.txt").write_text(_kv(m))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scenario")
    ap.add_argument("--env", choices=ENVS, required=True)
    ap.add_argument("--arm", choices=ARMS, required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--results", default="results")
    ap.add_argument("--date", default=_dt.date.today().strftime("%Y%m%d"))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sim", help="SIM name (home runs on mobile data)")
    ap.add_argument("--wan-iface", help="WAN interface for the SIM byte counters")
    ap.add_argument("--server", help="home: server IP the client roles use")
    ap.add_argument("--config", default="configs/home_pc.local.json")
    a = ap.parse_args(argv)
    sc = load_scenario(a.scenario)
    day = Path(a.results) / a.date
    out = run_dir(a.results, a.date, a.env, sc["name"], a.arm, a.run)
    budget = None
    if a.env == "lab":
        ex = LabExecutor()
    else:
        if not a.server:
            ap.error("--server is required for --env home")
        ex = HomeExecutor(a.server, a.config)
        if a.sim:
            from scenarios.data_budget import DataBudget
            budget = DataBudget(day)
    try:
        r = run(sc, a.env, a.arm, a.run, out, a.seed, ex, day_dir=day, budget=budget,
                sim=a.sim, wan_iface=a.wan_iface, date=a.date)
    except RunnerError as e:
        print(f"runner: {e}", file=sys.stderr)
        return 1
    print(f"{r['label']} {r['status']}: {r['outdir']}")
    return 0 if r["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
