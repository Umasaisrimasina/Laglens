"""CLI: python -m laglens --config configs/lab.json [--dry-run] [--level ADDON]
[--no-dashboard] [--once] [--seconds N] [--safe-mode] [--reset]  (docs/02 section 5.13)."""
from __future__ import annotations

import argparse
import ipaddress
import os
import queue
import sys
import threading

from laglens.core import config as cfgmod
from laglens.core.contracts import Level
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell

LEVELS = [Level.FULL, Level.PARTIAL, Level.ADDON, Level.DIAGNOSE]
TOKEN_ENV = "LAGLENS_TOKEN"


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="laglens", description="LagLens gateway daemon")
    p.add_argument("--config")
    p.add_argument("--replay", metavar="FILE", help="serve a recorded decisions.jsonl (no root)")
    p.add_argument("--host", default="127.0.0.1", help="replay bind address")
    p.add_argument("--port", type=int, default=8080, help="replay port")
    p.add_argument("--dry-run", action="store_true", help="log commands, run none")
    p.add_argument("--level", choices=[l.value for l in LEVELS] + [l.value.lower() for l in LEVELS],
                   help="force a capability level")
    p.add_argument("--no-dashboard", action="store_true")
    p.add_argument("--once", action="store_true", help="one loop iteration, then exit")
    p.add_argument("--seconds", type=float, help="stop after N seconds")
    p.add_argument("--safe-mode", action="store_true", help="apply safe mode and exit")
    p.add_argument("--reset", action="store_true", help="remove everything LagLens created and exit")
    p.add_argument("--reset-on-exit", action="store_true")
    return p.parse_args(argv)


def _start_dashboard(state, log, intents, host, port, token, max_boosts=2):
    try:
        from laglens.ui import server
    except ImportError:
        server = None
    if server is None or not hasattr(server, "serve"):
        log.write("error", where="dashboard", message="ui server not available; running without it")
        return
    threading.Thread(target=server.serve, args=(state, log, intents, host, port, token),
                     kwargs={"max_boosts": max_boosts, "ack_wait_s": 2.0},
                     daemon=True, name="dashboard").start()


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.replay:
        from laglens.ui import replay
        return replay.run(args.replay, args.host, args.port, args.seconds)
    if not args.config:
        print("laglens: --config is required (or use --replay FILE)", file=sys.stderr)
        return 2
    try:
        cfg = cfgmod.load(args.config)
    except cfgmod.ConfigError as e:
        print(f"laglens: {e}", file=sys.stderr)
        return 2
    if args.dry_run:
        cfg.dry_run = True
    if args.level:
        cfg.level_override = Level(args.level.upper())

    # None = the server generates a token and writes it to a 0600 file (spec 05 task 1);
    # LAGLENS_TOKEN is an accepted explicit override.
    token = os.environ.get(TOKEN_ENV) or None
    use_ui = cfg.dashboard.enabled and not args.no_dashboard and not (
        args.safe_mode or args.reset)

    shell = Shell(cfg.dry_run)
    log = DecisionLog(cfg.log_path)
    from laglens.act.enforcer import Enforcer
    if args.safe_mode or args.reset:
        enf = Enforcer(cfg, shell, log)
        if args.reset:
            enf.reset()
            log.write("enforce", op="reset")
        else:
            enf.safe_mode()
            log.write("safe_mode", reason="--safe-mode")
        return 0

    from laglens import daemon
    state = daemon.State()
    intents: queue.Queue = queue.Queue()
    if use_ui:
        _start_dashboard(state, log, intents, cfg.dashboard.host, cfg.dashboard.port, token,
                         cfg.safety.max_boosts)
    return daemon.run(cfg, shell=shell, log=log, seconds=args.seconds,
                      loops=1 if args.once else None, intents=intents, state=state,
                      reset_on_exit=args.reset_on_exit)


if __name__ == "__main__":
    sys.exit(main())
