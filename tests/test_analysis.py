"""analysis/ on small fake result folders (spec 06 task 6). Stdlib only except the chart test."""
import json
import tempfile
import unittest
from pathlib import Path

from analysis import anonymise, summarize_matrix as sm


def w(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def jl(p, rows):
    w(p, "".join(json.dumps(r) + "\n" for r in rows))


def make_s1(day, arm, k, load_ms, goodput, ldir="emulated", status="ok"):
    d = day / ldir / "S1" / arm / f"run{k}"
    w(d / "idle_rtt.txt", "\n".join(["20.0"] * 50))
    w(d / "load_rtt.txt", "\n".join(str(load_ms + (i % 5)) for i in range(200)))
    w(d / "summary.json", json.dumps({"download_goodput_mbps": goodput}))
    w(d / "manifest.txt", f"scenario=S1\narm={arm}\nstatus={status}\nkernel=6.8-test\n"
      + ("error=boom\n" if status != "ok" else ""))


def write_ts(d, spike_from, spike_to, spacing=0.0227, loss_from=None, loss_to=None,
             start_epoch=1000.0, total=50.0):
    """load_rtt_ts.txt as the runner writes it: replies only, real spacing, optional lost gap.
    RTT is 200 ms for probe-seconds [spike_from, spike_to), else 21 ms."""
    lines = [f"# start_epoch={start_epoch}"]
    t, seq = 0.0, 0
    while t < total:
        seq += 1
        lost = loss_from is not None and loss_from <= t < loss_to
        if not lost:
            rtt = 200.0 if spike_from <= t < spike_to else 21.0
            lines.append(f"{start_epoch + t + rtt / 1000.0:.6f} {seq} {rtt}")
        t += spacing
    w(d / "load_rtt_ts.txt", "\n".join(lines))


def make_s2(day, arm, k, settle_after, ts=None):
    """probe starts at t=20 s; drop at 30 s (10 s in), back at 60 s. RTT is high for
    `settle_after` seconds after the drop, then idle-like."""
    d = day / "emulated" / "S2" / arm / f"run{k}"
    n = int(50 / sm.PROBE_INTERVAL_S)
    rtt = []
    for i in range(n):
        t = i * sm.PROBE_INTERVAL_S
        rtt.append(200.0 if 10 <= t < 10 + settle_after else 21.0)
    w(d / "idle_rtt.txt", "\n".join(["20.0"] * 50))
    w(d / "load_rtt.txt", "\n".join(map(str, rtt)))
    if ts is not None:
        write_ts(d, **ts)
    ev = [{"t": 15.0, "event": "start", "op": "set_arm", "step": {"op": "set_arm"}},
          {"t": 20.0, "event": "start", "op": "probe", "step": {"op": "probe"}},
          {"t": 30.0, "event": "inject", "op": "inject", "t_start": 30.0, "t_end": 30.1,
           "truth": "LINE_DOWN", "step": {"op": "inject", "action": "step_rate", "rate": "20mbit"}},
          {"t": 60.0, "event": "inject", "op": "inject", "t_start": 60.0, "t_end": 60.1,
           "step": {"op": "inject", "action": "step_rate", "rate": "100mbit"}}]
    jl(d / "events.jsonl", ev)
    w(d / "manifest.txt", "scenario=S2\nstatus=ok\nkernel=6.8-test\n")
    return d


class TestSummarize(unittest.TestCase):
    def test_report_from_fake_tree(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t) / "20261211"
            for k in (1, 2, 3):
                make_s1(day, "none", k, 120 + k, 90.0)
                make_s1(day, "static", k, 40 + k, 85.0)
                make_s1(day, "laglens", k, 30 + k, 88.0)
            make_s1(day, "laglens", 4, 30, 80.0, status="failed")
            make_s1(day, "none", 1, 100, 50.0, ldir="real_home")
            w(day / "skipped.txt", "autorate | not working within the 30 min cap (D6)\n")
            rc = sm.main([str(day)])
            self.assertEqual(rc, 0)
            rep = (day / "REPORT.md").read_text()
            self.assertIn("S1 . ISO download during a call (EMULATED", rep)
            self.assertIn("N=3", rep)
            self.assertIn("none (n=3)", rep)
            self.assertIn("laglens (n=3)", rep)         # the failed run is excluded
            self.assertIn("REAL HOME (separate", rep)
            self.assertIn("autorate", rep)
            self.assertIn("boom", rep)
            self.assertIn("Results that do not favour us", rep)
            # laglens added p95 is about 12-15 ms here, so the 30 ms target is met
            self.assertNotIn("misses the target < 30", rep)

    def test_added_latency_value(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s1(day, "none", 1, 120, 90.0)
            r = sm.load_runs(day)[0]
            # load values 120..124 repeated: p95 = 124, idle median 20 => 104
            self.assertAlmostEqual(r["probe"]["added_p95"], 104.0, places=1)
            self.assertAlmostEqual(r["probe"]["rpm"], 60000 / 122.0, places=1)

    def test_worse_than_baseline_is_reported(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            for k in (1, 2):
                make_s1(day, "static", k, 20, 90.0)
                make_s1(day, "laglens", k, 60, 90.0)
            rep = sm.build_report(day)
            self.assertIn("is worse than static", rep)
            self.assertIn("misses the target", rep)

    def test_s2_settle_time(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s2(day, "laglens", 1, settle_after=8, ts=dict(spike_from=10, spike_to=18))
            # never settles inside the 30 s drop window
            make_s2(day, "static", 1, settle_after=100, ts=dict(spike_from=10, spike_to=100))
            runs = {r["arm"]: r for r in sm.load_runs(day)}
            self.assertAlmostEqual(runs["laglens"]["s2"]["settle_s"], 8, delta=1.01)
            self.assertIsNone(runs["static"]["s2"]["settle_s"])
            self.assertEqual(runs["static"]["s2"]["settle_basis"], "timestamps")
            self.assertIn("never settled", sm.build_report(day))

    def test_s2_settle_uses_timestamps_not_index(self):
        # spike 1.2 s long right after the drop at probe second 10, ping spacing 22.7 ms and a
        # 3 s gap of lost probes before the drop: the index maps the drop to the wrong place
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s2(day, "laglens", 1, settle_after=0,
                    ts=dict(spike_from=10, spike_to=11.2, loss_from=5, loss_to=8))
            r = sm.load_runs(day)[0]
            self.assertAlmostEqual(r["s2"]["settle_s"], 1.2, delta=1.01)
            self.assertGreater(r["s2"]["settle_s"], 0.0)

    def test_s2_restore_is_not_settling(self):
        # static-like: bloated through the whole drop (probe s 10 to 40), fine once the line is
        # restored at 40. The restore must not count as settling.
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s2(day, "static", 1, settle_after=0, ts=dict(spike_from=10, spike_to=40.5))
            r = sm.load_runs(day)[0]
            self.assertIsNone(r["s2"]["settle_s"])
            self.assertEqual(r["s2"]["settle_basis"], "timestamps")
            self.assertGreater(r["s2"]["after_p95"], 100)
            self.assertIn("never settled", sm.build_report(day))

    def test_s2_without_timestamps_is_na(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s2(day, "laglens", 1, settle_after=8)
            make_s2(day, "static", 1, settle_after=100)
            r = sm.load_runs(day)[0]
            self.assertIsNone(r["s2"]["settle_s"])
            self.assertEqual(r["s2"]["settle_basis"], "index (unreliable)")
            rep = sm.build_report(day)
            self.assertIn("n/a (no probe timestamps)", rep)
            self.assertNotIn("never settled", rep)
            self.assertNotIn("S2 settle time", rep)

    def test_s3_jain_and_starvation(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "emulated" / "S3" / "none" / "run1"
            w(d / "idle_rtt.txt", "20\n20\n")
            w(d / "game_rtt.txt", "\n".join(["60"] * 100))
            w(d / "tv_goodput.json", json.dumps({"tv1": 8.0, "tv2": 8.0, "tv3": 0.1}))
            r = sm.load_runs(Path(t))[0]
            self.assertAlmostEqual(r["s3"]["game_p95"], 40.0)
            self.assertTrue(r["s3"]["starved"])
            self.assertLess(r["s3"]["jain"], 0.9)

    def test_locator_scores(self):
        events = [{"t": 15.0, "event": "start", "op": "set_arm", "step": {}},
                  {"event": "inject", "t_start": 30.0, "truth": "LINE_DOWN", "step": {}},
                  {"event": "inject", "t_start": 60.0, "truth": "ISP_PATH", "step": {}}]
        dec = [{"type": "start", "ts": 1000.0},                      # run second 15 -> t0 = 985
               {"type": "verdict", "ts": 985 + 32.0, "kind": "LINE_DOWN"},
               {"type": "verdict", "ts": 985 + 45.0, "kind": "HOME_UPLOADER"}]  # false positive
        per = sm.locator_scores(events, dec)
        self.assertEqual(per["LINE_DOWN"]["tp"], 1)
        self.assertEqual(per["ISP_PATH"]["fn"], 1)
        self.assertEqual(per["HOME_UPLOADER"]["fp"], 1)
        self.assertAlmostEqual(per["LINE_DOWN"]["times"][0], 2.0)

    def test_empty_folder(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertIn("No run folders", sm.build_report(Path(t)))

    def test_does_not_touch_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s1(day, "none", 1, 100, 90.0)
            before = sorted(str(p) for p in day.rglob("*") if p.is_file())
            sm.main([str(day)])
            after = sorted(str(p) for p in day.rglob("*") if p.is_file())
            self.assertEqual(after, sorted(before + [str(day / "REPORT.md")]))

    def test_s1_base_rtt_is_10ms(self):
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            make_s1(day, "none", 1, 100, 90.0)
            rep = sm.build_report(day)
            self.assertIn("base RTT 10 ms", rep, "S1 heading must state base RTT 10 ms (one-way delay)")
            self.assertNotIn("base RTT 20 ms", rep, "Report should use 10 ms, not 20 ms (which is round-trip)")


class TestAnonymise(unittest.TestCase):
    def test_roles_and_hosts(self):
        a = anonymise.Anonymiser()
        s = a.text("src 10.0.1.2 dst 203.0.113.9 mac aa:bb:cc:dd:ee:ff v6 fd00:3::2 lo 127.0.0.1 "
                   "again 203.0.113.9 time 12:30:45 ver 1.2.3.4.5")
        self.assertIn("src call_client", s)
        self.assertIn("mac host-1", s)   # MACs are replaced first
        self.assertIn("dst host-2", s)
        self.assertIn("v6 server", s)
        self.assertIn("lo 127.0.0.1", s)
        self.assertIn("again host-2", s)
        self.assertIn("12:30:45", s)
        self.assertNotIn("203.0.113.9", s)

    def test_tree_copy_not_in_place(self):
        with tempfile.TemporaryDirectory() as t:
            src, dst = Path(t) / "src", Path(t) / "dst"
            w(src / "a" / "x.txt", "ping 10.0.3.2\n")
            (src / "b.bin").write_bytes(b"\x00\x01")
            r = anonymise.anonymise_tree(src, dst)
            self.assertEqual(r["files"], 1)
            self.assertEqual((dst / "a" / "x.txt").read_text(), "ping server\n")
            self.assertEqual((src / "a" / "x.txt").read_text(), "ping 10.0.3.2\n")
            with self.assertRaises(SystemExit):
                anonymise.anonymise_tree(src, dst)


class TestCharts(unittest.TestCase):
    def test_charts_or_skip(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("matplotlib not installed")
        from analysis import make_charts
        with tempfile.TemporaryDirectory() as t:
            day = Path(t)
            for k in (1, 2):
                make_s1(day, "none", k, 100, 90.0)
                make_s1(day, "laglens", k, 30, 88.0)
            made = make_charts.make_charts(day, day / "charts")
            self.assertTrue(any(p.name == "emulated_s1_added_p95.png" for p in made))


if __name__ == "__main__":
    unittest.main()
