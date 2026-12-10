"""Single entry point for every system command (docs/02 5.1, steering tech.md).

Argv lists only, never shell=True, 10 s timeout, optional netns and SSH prefix,
dry-run records state-changing commands without executing them.
"""
import re
import shlex
import subprocess

from laglens.core import validate

TIMEOUT_S = 10
_SSH_RE = re.compile(r"^[A-Za-z0-9_.-]+@[A-Za-z0-9_.:-]+$|^[A-Za-z0-9_.:-]+$")


class ShellError(Exception):
    """A command failed (non-zero exit, timeout, or missing binary)."""


class Shell:
    def __init__(self, dry_run: bool, netns: str = "", ssh: str = ""):
        if netns:
            validate.iface(netns)  # same charset family; blocks injection
        if ssh and (ssh.startswith("-") or not _SSH_RE.match(ssh)):
            raise ValueError(f"invalid ssh target: {ssh!r}")
        self.dry_run = dry_run
        self.netns = netns
        self.ssh = ssh
        self.history: list[str] = []

    def _full(self, argv):
        if isinstance(argv, str) or not argv or not all(isinstance(a, str) for a in argv):
            raise TypeError("argv must be a non-empty list of strings")
        full = list(argv)
        if self.netns:
            full = ["ip", "netns", "exec", self.netns] + full
        if self.ssh:
            # ssh sends one command string to the remote shell, so quote each arg.
            full = ["ssh", "-o", "BatchMode=yes", "--", self.ssh, shlex.join(full)]
        return full

    def _exec(self, full) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(full, capture_output=True, text=True,
                                  timeout=TIMEOUT_S, shell=False)
        except subprocess.TimeoutExpired as e:
            raise ShellError(f"timeout after {TIMEOUT_S}s: {shlex.join(full)}") from e
        except OSError as e:
            raise ShellError(f"cannot execute {full[0]}: {e}") from e

    def run(self, argv, check: bool = False) -> str:
        """Run a state-changing command. In dry-run: record only, return ''."""
        full = self._full(argv)
        self.history.append(shlex.join(full))
        if self.dry_run:
            return ""
        try:
            p = self._exec(full)
        except ShellError:
            if check:
                raise
            return ""
        if p.returncode != 0 and check:
            raise ShellError(f"exit {p.returncode}: {shlex.join(full)}: {p.stderr.strip()}")
        return p.stdout

    def read(self, argv) -> str:
        """Run a read-only command. Always executes; '' on any failure."""
        try:
            p = self._exec(self._full(argv))
        except ShellError:
            return ""
        return p.stdout if p.returncode == 0 else ""

    def ok(self, argv) -> bool:
        """True if the command exits 0 (always executes, not recorded)."""
        try:
            return self._exec(self._full(argv)).returncode == 0
        except ShellError:
            return False
