"""Mobile-data budget for real-home SIM runs (docs/04 section 9, docs/12 3b, decision D17).

Rules:
- 2 GB (2048 MB) per SIM per test day, cumulative, counted per SIM. A new run never
  resets the allowance: the state is the data_usage.csv of the day.
- A SIM run may start only if cumulative_mb + planned_mb <= 1600 MB, which leaves
  margin for uplink, probes and retries.
- A running SIM run is aborted when its own byte counter reaches the planned budget,
  or when the cumulative total would reach the hard 2048 MB limit.

Usage is read from the WAN interface counters (rx + tx) before and after the run.
1 MB here is 1,000,000 bytes, which counts slightly more than 1 MiB (conservative).
Counters are injectable so tests use fake ones.
"""
import csv
import datetime as _dt
from pathlib import Path

LIMIT_MB = 2048.0       # per SIM per day (the provider limit)
STOP_MB = 1600.0        # a run may not start if used + planned would exceed this
PROBE_MB_PER_S = 0.02   # call probe (50 pps, 160 B, both ways) plus headers
BYTES_PER_MB = 1_000_000
CSV_NAME = "data_usage.csv"
CSV_FIELDS = ["time", "sim", "run_id", "run_mb", "cumulative_mb"]


class DataBudgetError(Exception):
    """A SIM run is not allowed, or its budget configuration is unsafe."""


def read_sys_counters(iface: str) -> int:
    """rx_bytes + tx_bytes of a network interface (Linux sysfs)."""
    if not iface or "/" in iface or iface.startswith("."):
        raise DataBudgetError(f"invalid interface name: {iface!r}")
    base = Path("/sys/class/net") / iface / "statistics"
    try:
        return int((base / "rx_bytes").read_text()) + int((base / "tx_bytes").read_text())
    except (OSError, ValueError) as e:
        raise DataBudgetError(f"cannot read byte counters of {iface}: {e}") from e


def estimate_planned_mb(scenario: dict, sim: bool = True) -> float:
    """Planned data use of one run, from the scenario steps.

    A start_load step needs `planned_mb` or a `bitrate_mbps` cap (MB = Mbps * s / 8);
    an uncapped load cannot be budgeted and is refused. Probe steps add a small
    fixed rate. A scenario-level `planned_mb` overrides the estimate.
    """
    if "planned_mb" in scenario:
        return float(scenario["planned_mb"])
    total = 0.0
    for st in scenario.get("steps", []):
        op = st.get("op")
        if op == "start_load":
            if "planned_mb" in st:
                total += float(st["planned_mb"])
            elif "bitrate_mbps" in st and "seconds" in st:
                total += float(st["bitrate_mbps"]) * float(st["seconds"]) / 8.0
            elif sim:
                raise DataBudgetError(
                    "start_load has no planned_mb or bitrate_mbps cap: refusing an "
                    "uncapped load on a SIM")
        elif op in ("idle_probe", "probe"):
            total += PROBE_MB_PER_S * float(st.get("seconds", 0))
    return round(total, 3)


class RunMeter:
    """Byte-counter window of one SIM run."""

    def __init__(self, budget, sim, run_id, wan, planned_mb, start_bytes):
        self.budget, self.sim, self.run_id = budget, sim, run_id
        self.wan, self.planned_mb, self.start_bytes = wan, planned_mb, start_bytes
        self.start_cumulative = budget.cumulative_mb(sim)
        self.finished = False

    def used_mb(self) -> float:
        now = self.budget.counters(self.wan)
        # A counter that went backwards was reset (interface restart): count what we see.
        delta = now - self.start_bytes if now >= self.start_bytes else now
        return delta / BYTES_PER_MB

    def exhausted(self) -> bool:
        """True when the run used up its budget and the load must stop."""
        used = self.used_mb()
        return (used >= self.planned_mb
                or self.start_cumulative + used >= self.budget.limit_mb)


class DataBudget:
    def __init__(self, day_dir, counters=read_sys_counters, limit_mb=LIMIT_MB,
                 stop_mb=STOP_MB, now=None):
        self.day_dir = Path(day_dir)
        self.counters = counters
        self.limit_mb = float(limit_mb)
        self.stop_mb = float(stop_mb)
        self._now = now or (lambda: _dt.datetime.now().isoformat(timespec="seconds"))
        self.csv_path = self.day_dir / CSV_NAME

    def rows(self) -> list:
        if not self.csv_path.exists():
            return []
        with self.csv_path.open(newline="") as f:
            return list(csv.DictReader(f))

    def cumulative_mb(self, sim: str) -> float:
        """Total MB recorded for this SIM today (never reset by a new run)."""
        total = 0.0
        for r in self.rows():
            if r.get("sim") == sim:
                total += float(r["run_mb"])
        return round(total, 3)

    def allow(self, sim: str, planned_mb: float) -> bool:
        """Stop-before-limit rule: cumulative + planned must stay <= 1600 MB."""
        if not sim:
            raise DataBudgetError("a SIM name is required")
        if planned_mb < 0:
            raise DataBudgetError("planned_mb must be >= 0")
        return self.cumulative_mb(sim) + float(planned_mb) <= self.stop_mb

    def begin(self, sim: str, run_id: str, wan: str, planned_mb: float) -> RunMeter:
        if not self.allow(sim, planned_mb):
            raise DataBudgetError(
                f"refusing run {run_id} on SIM {sim}: {self.cumulative_mb(sim):.1f} MB used "
                f"+ {planned_mb:.1f} MB planned would exceed {self.stop_mb:.0f} MB "
                f"(limit {self.limit_mb:.0f} MB per SIM per day). Use fibre or the "
                f"EMULATED lab for this run.")
        return RunMeter(self, sim, run_id, wan, float(planned_mb), self.counters(wan))

    def finish(self, meter: RunMeter) -> dict:
        """Append the run to data_usage.csv (once) and return the row."""
        if meter.finished:
            raise DataBudgetError(f"run {meter.run_id} already recorded")
        meter.finished = True
        run_mb = round(meter.used_mb(), 3)
        row = {"time": self._now(), "sim": meter.sim, "run_id": meter.run_id,
               "run_mb": run_mb,
               "cumulative_mb": round(self.cumulative_mb(meter.sim) + run_mb, 3)}
        self.day_dir.mkdir(parents=True, exist_ok=True)
        new = not self.csv_path.exists()
        with self.csv_path.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)
        return row
