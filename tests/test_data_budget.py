"""Mobile-data budget with fake counters (spec 06 task 10, D17)."""
import tempfile
import unittest
from pathlib import Path

from scenarios import data_budget as db


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.day = Path(self.tmp.name)
        self.bytes = {"usb0": 5_000_000}
        self.b = db.DataBudget(self.day, counters=lambda w: self.bytes[w],
                               now=lambda: "2026-12-12T10:00:00")

    def run_mb(self, sim, run_id, mb, planned=None):
        m = self.b.begin(sim, run_id, "usb0", planned if planned is not None else mb)
        self.bytes["usb0"] += int(mb * 1_000_000)
        return self.b.finish(m)

    def test_csv_and_cumulative_per_sim(self):
        r1 = self.run_mb("jio", "r1", 400)
        r2 = self.run_mb("jio", "r2", 250)
        r3 = self.run_mb("airtel", "r3", 100)
        self.assertEqual((r1["run_mb"], r1["cumulative_mb"]), (400.0, 400.0))
        self.assertEqual(r2["cumulative_mb"], 650.0)
        self.assertEqual(r3["cumulative_mb"], 100.0)  # own allowance
        lines = (self.day / "data_usage.csv").read_text().splitlines()
        self.assertEqual(lines[0], "time,sim,run_id,run_mb,cumulative_mb")
        self.assertEqual(len(lines), 4)
        # a new DataBudget (new process) sees the same state: never resets
        self.assertEqual(db.DataBudget(self.day).cumulative_mb("jio"), 650.0)

    def test_threshold_1600_includes_planned_run(self):
        self.run_mb("jio", "r1", 1000)
        self.assertTrue(self.b.allow("jio", 600))      # 1600 exactly is allowed
        self.assertFalse(self.b.allow("jio", 600.1))   # over by a hair
        with self.assertRaises(db.DataBudgetError):
            self.b.begin("jio", "r2", "usb0", 700)
        self.assertTrue(self.b.allow("airtel", 1600))  # other SIM unaffected

    def test_abort_when_run_budget_used_up(self):
        m = self.b.begin("jio", "r1", "usb0", 100)
        self.bytes["usb0"] += 60_000_000
        self.assertFalse(m.exhausted())
        self.bytes["usb0"] += 40_000_000
        self.assertTrue(m.exhausted())

    def test_estimate_planned_mb(self):
        sc = {"steps": [{"op": "idle_probe", "seconds": 10},
                        {"op": "start_load", "seconds": 120, "bitrate_mbps": 40},
                        {"op": "probe", "seconds": 100}]}
        self.assertEqual(db.estimate_planned_mb(sc), 600 + 0.02 * 110)
        with self.assertRaises(db.DataBudgetError):  # uncapped load on a SIM
            db.estimate_planned_mb({"steps": [{"op": "start_load", "seconds": 30}]})


if __name__ == "__main__":
    unittest.main()
