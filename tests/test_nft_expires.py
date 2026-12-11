"""Unit tests for lab/nft_expires.py (the mark_check.sh parser) on canned `nft -n list set` text."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("nft_expires", ROOT / "lab" / "nft_expires.py")
ne = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ne)

ERR = "Error: No such file or directory; did you mean table 'x' in family inet?"


def listing(*elems):
    return ("table inet laglens {\n\tset bulk4 {\n\t\ttype ipv4_addr . inet_proto . inet_service\n"
            "\t\tflags timeout\n\t\ttimeout 1m\n\t\telements = { " + ", ".join(elems) + " }\n\t}\n}")


def el(ip, port, exp, proto="tcp"):
    return f"{ip} . {proto} . {port} timeout 1m expires {exp}"


def samples(items):
    return "\n".join(f"# {ts}\n{body}" for ts, body in items) + "\n"


class ParserTest(unittest.TestCase):
    def test_duration(self):
        self.assertAlmostEqual(ne.secs("59s123ms"), 59.123)
        self.assertEqual(ne.secs("1m"), 60)
        self.assertEqual(ne.secs("1m5s"), 65)

    def test_element_regex_numeric_and_service_names(self):
        pat = ne.element_pattern("10.0.1.2")
        s = samples([(1, listing(el("10.0.1.2", 5201, "59s500ms"), el("10.0.1.2", "http", "58s"),
                               el("10.0.1.3", 80, "10s")))])
        out = ne.series(s, pat)
        self.assertEqual(set(out), {"10.0.1.2 . tcp . 5201", "10.0.1.2 . tcp . http"})
        self.assertAlmostEqual(out["10.0.1.2 . tcp . 5201"][0][1], 59.5)

    def test_boost_plain_element(self):
        pat = ne.element_pattern("10.0.1.2")
        out = ne.series(samples([(1, "elements = { 10.0.1.2 expires 1m55s }")]), pat)
        self.assertEqual(out["10.0.1.2"][0][1], 115)

    def test_refresh_survival_and_unrefreshed(self):
        k = "a"
        self.assertTrue(ne.judge_refresh({k: [(0, 59), (65, 58.5)]})[0])
        self.assertFalse(ne.judge_refresh({k: [(0, 59), (30, 30), (55, 5)]})[0])
        self.assertFalse(ne.judge_refresh({k: [(0, 59), (50, 58)]})[0])   # span < 62 s
        self.assertTrue(ne.judge_refresh({k: [(0, 40), (5, 35), (10, 58)]})[0])   # fell then rose

    def test_pre_table_samples_skipped(self):
        s = samples([(1, ERR), (6, listing(el("10.0.1.2", 1, "59s"))), (11, ERR)])
        self.assertEqual([ts for ts, _ in ne.post_table(s)], [6, 11])
        self.assertEqual(ne.post_table(samples([(1, ERR)])), [])


class CheckTest(unittest.TestCase):
    def run_check(self, items, **files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        (d / "mark_samples.txt").write_text(samples(items))
        for n, t in files.items():
            (d / n).write_text(t)
        return ne.check(d, "10.0.1.2", False, 2)

    def good(self):
        return [(0, ERR)] + [(5 + 5 * i, listing(el("10.0.1.2", 5201, "59s"))) for i in range(15)]

    def test_pass_ignores_leading_error_sample(self):
        rep = self.run_check(self.good())
        self.assertTrue(rep["ok"], rep["failures"])

    def test_error_after_table_exists_fails(self):
        items = self.good() + [(100, ERR)]
        rep = self.run_check(items)
        self.assertFalse(rep["ok"])
        self.assertTrue(any("after the table existed" in f for f in rep["failures"]))

    def test_daemon_log_and_decision_errors_fail(self):
        rep = self.run_check(self.good(), **{"daemon.log": ERR})
        self.assertTrue(any("daemon.log" in f for f in rep["failures"]))
        rep = self.run_check(self.good(), **{"decisions.jsonl": json.dumps({"type": "error", "message": "boom"})})
        self.assertTrue(any("error events" in f for f in rep["failures"]))

    def test_no_elements_fails(self):
        rep = self.run_check([(0, ERR), (5, listing())])
        self.assertFalse(rep["ok"])


if __name__ == "__main__":
    unittest.main()
