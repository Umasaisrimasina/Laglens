"""lab/stability.py on a synthetic decisions.jsonl (no Linux needed)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lab"))
import stability  # noqa: E402


def ev(ts, type, **kw):
    return dict(ts=ts, type=type, **kw)


def rate(ts, old, new, d="down"):
    return ev(ts, "rate", wan="wan1", dir=d, old_kbit=old, new_kbit=new)


BASE = [
    ev(0, "action", id="a1", kind="rate_cut", params={"wan": "wan1", "dir": "down", "kbit": 17000}),
    rate(1, 20000, 17000),
    ev(10, "verify", action_id="a1", outcome="keep"),
]


def prate(ts, old, new, aid, source="policy", d="down"):
    return ev(ts, "rate", wan="wan1", dir=d, old_kbit=old, new_kbit=new, source=source, action_id=aid)


def cut(ts, aid, kbit, d="down"):
    return ev(ts, "action", id=aid, kind="rate_cut", params={"wan": "wan1", "dir": d, "kbit": kbit})


# Captured VM events (old format: policy cuts have an action but no rate event).
VM = [
    rate(1797021758.1384652, 90000, 92700), rate(1797021759.137967, 92700, 95481),
    rate(1797021760.138196, 95481, 98345), rate(1797021775.1689997, 98345, 88510),
    cut(1797021777.0, "a1", 40000),
    ev(1797021786.0, "verify", action_id="a1", outcome="rollback"),
    rate(1797021786.6304893, 88510, 17497),
    cut(1797021795.0, "a2", 14872),
    ev(1797021796.1403718, "verify", action_id="a2", outcome="keep"),
] + [rate(t, o, n) for t, o, n in (
    (1797021826.1430254, 14872, 15318), (1797021827.1437042, 15318, 15777),
    (1797021828.1438644, 15777, 16250), (1797021829.1433299, 16250, 16737),
    (1797021830.1428592, 16737, 17239), (1797021831.1446002, 17239, 17756),
    (1797021836.143714, 17756, 18288), (1797021837.1446579, 18288, 18836),
    (1797021838.145924, 18836, 19401), (1797021839.1443558, 19401, 19983),
    (1797021840.1465974, 19983, 20582), (1797021841.1914382, 20582, 17846))] + [
    cut(1797021841.192, "a3", 15169),
    ev(1797021851.0, "verify", action_id="a3", outcome="keep"),
]


class StabilityTest(unittest.TestCase):
    def test_stable_run(self):
        r = stability.stability(BASE + [rate(40, 17000, 15000)], 20000, end_ts=100)
        self.assertTrue(r["keep_found"])
        self.assertEqual((r["upward_events"], r["seconds_above_margin"], r["max_rate_kbit"]),
                         (0, 0.0, 17000))

    def test_climb_is_measured(self):
        up = [rate(20, 17000, 22000), rate(21, 22000, 26000), rate(30, 26000, 19000)]
        r = stability.stability(BASE + up, 20000, end_ts=100, load_end_ts=20.5)
        self.assertEqual(r["upward_events"], 2)
        self.assertEqual(r["upward_events_after_load_end"], 1)
        self.assertEqual(r["max_rate_kbit"], 26000)
        self.assertEqual(r["seconds_above_margin"], 9.0)   # 26000 > 23000 from t=21 to t=30
        self.assertEqual(r["excursions_above_margin"], 1)

    def test_no_keep_and_other_direction_ignored(self):
        r = stability.stability([rate(1, 1, 2)], 20000)
        self.assertFalse(r["keep_found"])
        r = stability.stability(BASE, 20000, direction="up")
        self.assertFalse(r["keep_found"])

    def test_old_format_action_only_cuts_are_derived(self):
        tl = stability.effective_rates(
            [rate(1, 90, 80), cut(2, "a1", 50), rate(3, 50, 55)], "down")
        self.assertEqual(tl, [(1, 90, 80, "estimator"), (2, 80, 50, "policy"), (3, 50, 55, "estimator")])

    def test_new_format_rate_events_not_double_counted(self):
        evs = [rate(1, 90, 80), prate(2, 80, 50, "a1"), cut(2, "a1", 50),
               ev(3, "verify", action_id="a1", outcome="keep")]
        tl = stability.effective_rates(evs, "down")
        self.assertEqual(tl, [(1, 90, 80, "estimator"), (2, 80, 50, "policy")])

    def test_rollback_restores_old_rate_derived_and_logged(self):
        old = [rate(1, 90, 80), cut(2, "a1", 50), ev(5, "verify", action_id="a1", outcome="rollback")]
        self.assertEqual(stability.effective_rates(old, "down")[-1], (5, 50, 80, "rollback"))
        new = [rate(1, 90, 80), prate(2, 80, 50, "a1"), cut(2, "a1", 50),
               prate(5, 50, 80, "a1", "rollback"), ev(5, "verify", action_id="a1", outcome="rollback")]
        tl = stability.effective_rates(new, "down")
        self.assertEqual(tl[-1], (5, 50, 80, "rollback"))
        self.assertEqual(len(tl), 3)
        self.assertEqual(stability._rate_at(tl, 4), 50)
        self.assertEqual(stability._rate_at(tl, 6), 80)
        self.assertEqual(stability._rate_at(tl, 0.5), 90)   # before the first entry: its old rate

    def test_policy_cut_after_keep_is_part_of_the_timeline(self):
        evs = BASE + [cut(30, "a2", 16000), ev(35, "verify", action_id="a2", outcome="keep")]
        r = stability.stability(evs, 20000, end_ts=100)
        self.assertEqual(r["final_rate_kbit"], 16000)
        self.assertEqual(r["rate_sources"], {"estimator": 0, "policy": 1, "rollback": 0})

    def test_vm_regression_old_format_log(self):
        r = stability.stability(VM, 20000, end_ts=1797021875.088, load_end_ts=1797021875.088)
        self.assertEqual(r["rate_at_keep_kbit"], 14872)
        self.assertEqual(r["final_rate_kbit"], 15169)
        self.assertEqual(r["rate_sources"]["policy"], 1)   # a3
        self.assertEqual(r["rate_sources"]["estimator"], 12)

    def test_step_back_recovery_fields(self):
        r = stability.stability(VM, 20000, end_ts=1797021875.088, step_back_ts=1797021845.085,
                                back_isp_kbit=100000)
        self.assertEqual(r["rate_at_step_back_kbit"], 15169)
        self.assertEqual(r["regain_target_kbit"], 80000)
        self.assertIsNone(r["time_to_regain_s"])
        self.assertIsNone(r["max_rate_after_step_back_kbit"])
        self.assertEqual(r["upward_events_after_step_back"], 0)
        self.assertEqual(r["final_rate_vs_back_isp"], 0.152)
        self.assertEqual(r["max_rate_kbit"], 20582)
        # margin and stats stop at the step-back (a3 cut at 841.19 is within the window)
        self.assertEqual(r["seconds_above_margin"], 0.0)   # 20582 < 23000

    def test_step_back_regain_reached(self):
        evs = VM + [rate(1797021850.0, 15169, 40000), rate(1797021860.0, 40000, 85000)]
        r = stability.stability(evs, 20000, end_ts=1797021875.088, step_back_ts=1797021845.085,
                                back_isp_kbit=100000, regain_frac=0.8)
        self.assertEqual(r["time_to_regain_s"], 14.9)
        self.assertEqual(r["max_rate_after_step_back_kbit"], 85000)
        self.assertEqual(r["upward_events_after_step_back"], 2)
        self.assertEqual(r["final_rate_kbit"], 85000)
        self.assertEqual(r["final_rate_vs_back_isp"], 0.85)
        self.assertEqual(r["regain_frac"], 0.8)
        self.assertEqual(r["seconds_above_margin"], 0.0)   # window ends at the step-back

    def test_no_step_back_keeps_old_fields_only(self):
        r = stability.stability(BASE, 20000, end_ts=100)
        self.assertNotIn("time_to_regain_s", r)
        self.assertEqual(r["label"], "EMULATED, SMOKE ONLY")

    def test_cli_step_back_flags(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "decisions.jsonl"
            p.write_text("\n".join(json.dumps(e) for e in BASE + [rate(50, 17000, 90000)]) + "\n")
            r = subprocess.run([sys.executable, str(ROOT / "lab" / "stability.py"), str(p),
                                "--isp-kbit", "20000", "--end-ts", "100", "--step-back-ts", "40",
                                "--back-isp-kbit", "100000"],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)
            rep = json.loads(r.stdout)
            self.assertEqual(rep["time_to_regain_s"], 10.0)
            self.assertEqual(rep["regain_frac"], 0.8)

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "decisions.jsonl"
            p.write_text("\n".join(json.dumps(e) for e in BASE) + "\nnot json\n")
            out = Path(t) / "stability.json"
            r = subprocess.run([sys.executable, str(ROOT / "lab" / "stability.py"), str(p),
                                "--isp-kbit", "20000", "--out", str(out)],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(out.read_text())["label"], "EMULATED, SMOKE ONLY")


if __name__ == "__main__":
    unittest.main()
