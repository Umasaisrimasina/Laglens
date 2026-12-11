"""Replay mode: build the dashboard state from a recorded decisions.jsonl (spec 05 task 2)."""
import http.client
import json
import os
import threading
import unittest

from laglens.__main__ import main
from laglens.ui import replay

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "fixtures", "sample_decisions.jsonl")


class ReplayTest(unittest.TestCase):
    def get(self, srv, path):
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        c.request("GET", path)
        r = c.getresponse()
        return r.status, json.loads(r.read())

    def test_view_from_fixture(self):
        v = replay.build_view(replay.load_events(FIXTURE))
        self.assertEqual(v["level"], "ADDON")
        self.assertEqual(v["wans"][0]["name"], "wan1")
        self.assertEqual(v["verdict"]["kind"], "LINE_DOWN")
        self.assertTrue(v["safe_mode"])             # the fixture ends with safe_mode

    def test_serves_fixture_and_is_read_only(self):
        srv = replay.make_replay_server(FIXTURE, "127.0.0.1", 0, out=lambda *_: None)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        st, body = self.get(srv, "/api/state")
        self.assertEqual(st, 200)
        self.assertEqual(body["level"], "ADDON")
        self.assertTrue(any("SYNTHETIC EXAMPLE" in r for r in body["reports"]))
        st, ev = self.get(srv, "/api/events?since=1765537450")
        self.assertTrue(all(e["ts"] > 1765537450 for e in ev["events"]))
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        c.request("POST", "/api/intent/boost", body=b'{"ip":"10.0.1.2","minutes":5}',
                  headers={"Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        self.assertEqual(r.status, 403)

    def test_cli_replay_exits_cleanly(self):
        self.assertEqual(main(["--replay", FIXTURE, "--port", "0", "--seconds", "0.3"]), 0)


if __name__ == "__main__":
    unittest.main()
