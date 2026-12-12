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
        self.assertEqual(r["anchor_kind"], "kept_policy_cut")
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
        self.assertEqual(r["anchor_kind"], "start")
        self.assertIn("rate_events_total", r)        # totals are always computed now
        self.assertIn("rate_sources_total", r)
        r = stability.stability(BASE, 20000, direction="up")
        self.assertFalse(r["keep_found"])            # BASE only cuts "down"
        self.assertEqual(r["anchor_kind"], "start")
        self.assertIn("window_s_total", r)

    def test_old_format_action_only_cuts_are_derived(self):
        tl = stability.effective_rates(
            [rate(1, 90, 80), cut(2, "a1", 50), rate(3, 50, 55)], "down")
        self.assertEqual(tl, [(1, 90, 80, "estimator", "wan1"), (2, 80, 50, "policy", "wan1"),
                                (3, 50, 55, "estimator", "wan1")])

    def test_new_format_rate_events_not_double_counted(self):
        evs = [rate(1, 90, 80), prate(2, 80, 50, "a1"), cut(2, "a1", 50),
               ev(3, "verify", action_id="a1", outcome="keep")]
        tl = stability.effective_rates(evs, "down")
        self.assertEqual(tl, [(1, 90, 80, "estimator", "wan1"), (2, 80, 50, "policy", "wan1")])

    def test_rollback_restores_old_rate_derived_and_logged(self):
        old = [rate(1, 90, 80), cut(2, "a1", 50), ev(5, "verify", action_id="a1", outcome="rollback")]
        self.assertEqual(stability.effective_rates(old, "down")[-1], (5, 50, 80, "rollback", "wan1"))
        new = [rate(1, 90, 80), prate(2, 80, 50, "a1"), cut(2, "a1", 50),
               prate(5, 50, 80, "a1", "rollback"), ev(5, "verify", action_id="a1", outcome="rollback")]
        tl = stability.effective_rates(new, "down")
        self.assertEqual(tl[-1], (5, 50, 80, "rollback", "wan1"))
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
        self.assertTrue(r["keep_found"])
        self.assertEqual(r["anchor_kind"], "kept_policy_cut")
        self.assertNotIn("time_to_regain_s", r)
        self.assertIn("rate_events_total", r)        # totals present even without a step-back
        self.assertEqual(r["label"], "EMULATED, SMOKE ONLY")

    def test_no_policy_cut_estimator_settled_anchor(self):
        # No kept policy cut; the estimator absorbs the step and settles at/below isp*margin.
        evs = [rate(100, 90000, 90000), rate(110, 90000, 50000), rate(125, 50000, 22000),
               rate(130, 22000, 21000), rate(140, 21000, 20000)]
        r = stability.stability(evs, 20000, end_ts=200, step_ts=120)   # limit = 23000
        self.assertFalse(r["keep_found"])
        self.assertEqual(r["anchor_kind"], "estimator_settled")
        self.assertEqual(r["anchor_ts"], 125)                 # first estimator event <= 23000 after step
        self.assertEqual(r["rate_at_anchor_kbit"], 22000)
        self.assertEqual(r["rate_at_keep_kbit"], 22000)       # alias kept for compatibility
        self.assertEqual(r["rate_events"], 2)                 # entries after the anchor (130, 140)
        self.assertEqual(r["rate_events_total"], 2)
        self.assertIn("rate_sources_total", r)

    def test_no_policy_cut_no_settle_step_anchor(self):
        # Estimator never settles at/below isp*margin after the step; anchor falls back to the step.
        evs = [rate(100, 90000, 90000), rate(130, 90000, 80000)]
        r = stability.stability(evs, 20000, end_ts=200, step_ts=120)
        self.assertFalse(r["keep_found"])
        self.assertEqual(r["anchor_kind"], "step")
        self.assertEqual(r["anchor_ts"], 120)
        self.assertIn("window_s_total", r)

    def test_no_policy_cut_no_step_start_anchor(self):
        evs = [rate(100, 90000, 80000), rate(130, 80000, 70000)]
        r = stability.stability(evs, 20000, end_ts=200)
        self.assertFalse(r["keep_found"])
        self.assertEqual(r["anchor_kind"], "start")
        self.assertEqual(r["anchor_ts"], 100)                 # first event ts
        self.assertIn("rate_events_total", r)

    def test_totals_and_recovery_present_when_not_kept(self):
        # keep_found False, but step-back info is given: _total and recovery fields must be present.
        evs = [rate(100, 90000, 80000), rate(130, 80000, 20000), rate(200, 20000, 70000)]
        r = stability.stability(evs, 20000, end_ts=300, step_ts=120, step_back_ts=150,
                                back_isp_kbit=100000, cap_kbit=90000)
        self.assertFalse(r["keep_found"])
        self.assertEqual(r["anchor_kind"], "estimator_settled")
        self.assertEqual(r["regain_target_kbit"], 72000)      # round(min(100000, 90000) * 0.8)
        self.assertIn("rate_sources_total", r)
        self.assertIn("policy_cuts_after_estimator_cut_total", r)
        self.assertIn("final_rate_vs_cap", r)
        self.assertIn("max_rate_kbit_total", r)

    def test_window_is_single_and_totals_are_whole_run(self):
        evs = BASE + [rate(20, 17000, 22000), rate(30, 22000, 15000),
                      rate(60, 15000, 30000), rate(70, 30000, 16000)]
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=40, back_isp_kbit=100000)
        self.assertEqual(r["window_end_ts"], 40)
        self.assertEqual((r["window_s"], r["window_s_total"]), (30.0, 90.0))
        self.assertEqual((r["rate_events"], r["rate_events_total"]), (2, 4))
        self.assertEqual((r["max_rate_kbit"], r["max_rate_kbit_total"]), (22000, 30000))
        self.assertEqual((r["upward_events"], r["upward_events_total"]), (1, 2))
        self.assertEqual(r["seconds_above_margin"], 0.0)   # 30000 after the window is not counted
        self.assertEqual(r["rate_sources"]["estimator"], 2)
        self.assertEqual(r["rate_sources_total"]["estimator"], 4)
        self.assertEqual(r["final_rate_kbit"], 16000)       # end of run
        self.assertEqual(r["rate_at_window_end_kbit"], 15000)

    def test_window_end_is_end_without_step_back(self):
        r = stability.stability(BASE, 20000, end_ts=100)
        self.assertEqual((r["window_end_ts"], r["window_s"], r["window_s_total"]), (100, 90.0, 90.0))

    def test_policy_cuts_after_estimator_cut(self):
        def pc(ts, aid, wan="wan1", d="down"):
            return ev(ts, "rate", wan=wan, dir=d, old_kbit=10000, new_kbit=8000,
                      source="policy", action_id=aid)

        def est(ts, wan="wan1", d="down"):
            return ev(ts, "rate", wan=wan, dir=d, old_kbit=12000, new_kbit=10000)
        evs = BASE + [est(20), pc(22.0, "p1"),            # 2.0 s, same wan/dir: counts
                      est(30), pc(32.5, "p2"),            # 2.5 s gap: no
                      est(40, wan="wan2"), pc(41, "p3"),  # other wan: no
                      est(50, d="up"), pc(51, "p4"),      # other dir: no
                      pc(60, "p5")]                        # no estimator cut: no
        r = stability.stability(evs, 20000, end_ts=100)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 1)
        self.assertEqual(r["policy_cuts_after_estimator_cut_total"], 1)
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=25, back_isp_kbit=100000)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 1)
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=21, back_isp_kbit=100000)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 0)
        self.assertEqual(r["policy_cuts_after_estimator_cut_total"], 1)

    def test_estimator_increase_is_not_a_preceding_cut(self):
        evs = BASE + [rate(20, 10000, 12000), ev(21, "rate", wan="wan1", dir="down", old_kbit=12000,
                                                 new_kbit=9000, source="policy", action_id="p1")]
        r = stability.stability(evs, 20000, end_ts=100)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 0)
        self.assertEqual(r["policy_cuts_after_estimator_cut_total"], 0)

    def test_boundaries_and_epoch_float_gap(self):
        evs = BASE + [rate(20, 17000, 22000), rate(40, 22000, 15000)]
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=40, back_isp_kbit=100000)
        self.assertEqual(r["rate_events"], 2)               # event at window_end_ts included
        evs = BASE + [rate(10, 17000, 30000), rate(20, 30000, 15000)]
        r = stability.stability(evs, 20000, end_ts=100)
        self.assertEqual(r["rate_events"], 1)               # event at keep_ts excluded
        b = 1797021800.1
        evs = [ev(b - 20, "action", id="a1", kind="rate_cut",
                  params={"wan": "wan1", "dir": "down", "kbit": 17000}),
               ev(b - 10, "verify", action_id="a1", outcome="keep"),
               rate(b, 12000, 10000), prate(b + 2.0, 10000, 8000, "p1")]
        r = stability.stability(evs, 20000, end_ts=b + 50)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 1)

    def test_step_back_zero_and_before_keep_are_clamped(self):
        r = stability.stability(BASE + [rate(20, 17000, 22000)], 20000, end_ts=100, step_back_ts=0)
        self.assertEqual(r["window_end_ts"], 10)
        self.assertEqual(r["rate_events"], 0)
        self.assertEqual(r["rate_at_window_end_kbit"], 17000)

    def test_old_logs_without_wan_do_not_crash_and_match(self):
        old = [dict(ts=20, type="rate", dir="down", old_kbit=12000, new_kbit=10000),
               dict(ts=21, type="rate", dir="down", old_kbit=10000, new_kbit=8000,
                    source="policy", action_id="p1")]
        r = stability.stability(BASE + old, 20000, end_ts=100)
        self.assertEqual(r["policy_cuts_after_estimator_cut"], 1)

    def test_policy_suppressed_counts_window_and_direction(self):
        sup = lambda ts, d: ev(ts, "suppressed", kind="rate_cut", wan="wan1", dir=d, reason="settle")
        evs = BASE + [sup(20, "down"), sup(21, "up"), sup(60, "down")]
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=40, back_isp_kbit=100000)
        self.assertEqual(r["policy_suppressed"], 1)

    def test_regain_target_uses_cap(self):
        evs = BASE + [rate(50, 17000, 72000)]
        r = stability.stability(evs, 20000, end_ts=100, step_back_ts=40, back_isp_kbit=100000,
                                regain_frac=0.8, cap_kbit=90000)
        self.assertEqual((r["regain_target_kbit"], r["cap_kbit"]), (72000, 90000))
        self.assertEqual(r["time_to_regain_s"], 10.0)
        self.assertEqual(r["final_rate_vs_cap"], 0.8)
        self.assertEqual(r["final_rate_vs_back_isp"], 0.72)

    def test_no_cap_keeps_old_target(self):
        r = stability.stability(BASE, 20000, end_ts=100, step_back_ts=40, back_isp_kbit=100000)
        self.assertEqual(r["regain_target_kbit"], 80000)
        self.assertNotIn("cap_kbit", r)
        self.assertNotIn("final_rate_vs_cap", r)

    def test_cli_cap_flag(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "decisions.jsonl"
            p.write_text("\n".join(json.dumps(e) for e in BASE) + "\n")
            r = subprocess.run([sys.executable, str(ROOT / "lab" / "stability.py"), str(p),
                                "--isp-kbit", "20000", "--end-ts", "100", "--step-back-ts", "40",
                                "--back-isp-kbit", "100000", "--cap-kbit", "90000"],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["regain_target_kbit"], 72000)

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
