"""Dashboard API tests on a real server at 127.0.0.1 port 0 (spec 05 tasks 1-3)."""
import http.client
import json
import os
import queue
import stat
import tempfile
import threading
import unittest

from laglens import daemon
from laglens.core.decisionlog import DecisionLog
from laglens.ui import server

UI = os.path.join(os.path.dirname(__file__), "..", "laglens", "ui")


class Running:
    def __init__(self, tc, host="127.0.0.1", token=None, state=None, **kw):
        self.tmp = tempfile.TemporaryDirectory()
        tc.addCleanup(self.tmp.cleanup)
        self.log = DecisionLog(os.path.join(self.tmp.name, "d.jsonl"))
        self.intents = queue.Queue()
        self.state = state or daemon.State()
        self.srv = server.make_server(self.state, self.log, self.intents, host, 0, token,
                                      out=lambda *_: None, **kw)
        self.t = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.t.start()
        tc.addCleanup(self.close)

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()

    def req(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=5)
        h = dict(headers or {})
        data = None
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        raw = r.read()
        c.close()
        try:
            return r.status, json.loads(raw)
        except ValueError:
            return r.status, raw


class ServerTest(unittest.TestCase):
    def test_state_and_static_on_loopback_without_token(self):
        s = Running(self)
        st, body = s.req("GET", "/api/state")
        self.assertEqual(st, 200)
        for k in ("level", "wans", "devices", "queues", "fairness", "verdict",
                  "actions_active", "boosts", "reports", "cpu_percent"):
            self.assertIn(k, body)
        st, page = s.req("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn(b"LagLens", page)
        self.assertEqual(s.req("GET", "/nope")[0], 404)

    def test_events_since(self):
        s = Running(self)
        s.log.write("verdict", ts=10.0, kind="X")
        s.log.write("verdict", ts=20.0, kind="Y")
        st, body = s.req("GET", "/api/events?since=15")
        self.assertEqual([e["kind"] for e in body["events"]], ["Y"])
        self.assertEqual(s.req("GET", "/api/events?since=abc")[0], 422)

    def test_token_file_mode_and_generation(self):
        s = Running(self)
        self.assertTrue(s.srv.token)
        self.assertGreaterEqual(len(s.srv.token), 40)
        mode = stat.S_IMODE(os.stat(s.srv.token_path).st_mode)
        self.assertEqual(mode, 0o600)

    def test_non_loopback_bind_without_token_refuses(self):
        with self.assertRaises(server.ServerError):
            server.make_server(daemon.State(), None, None, "192.0.2.1", 0, "")

    def test_bad_ip_422_and_valid_boost_queued(self):
        s = Running(self)
        self.assertEqual(s.req("POST", "/api/intent/boost", {"ip": "999.1.1.1", "minutes": 5})[0], 422)
        self.assertEqual(s.req("POST", "/api/intent/boost", {"ip": "10.0.1.2", "minutes": 0})[0], 422)
        self.assertEqual(s.req("POST", "/api/intent/boost", b"not json")[0], 422)
        st, body = s.req("POST", "/api/intent/boost", {"ip": "10.0.1.2", "minutes": 30})
        self.assertEqual(st, 200)
        self.assertEqual(s.intents.get_nowait(), {"kind": "boost", "ip": "10.0.1.2", "minutes": 30})

    def test_third_boost_409(self):
        s = Running(self)
        for ip in ("10.0.1.2", "10.0.1.3"):
            self.assertEqual(s.req("POST", "/api/intent/boost", {"ip": ip, "minutes": 5})[0], 200)
        self.assertEqual(s.req("POST", "/api/intent/boost", {"ip": "10.0.1.4", "minutes": 5})[0], 409)
        self.assertEqual(s.req("POST", "/api/intent/boost", {"ip": "10.0.1.2", "minutes": 5})[0], 409)

    def test_correct_and_cancel(self):
        s = Running(self)
        self.assertEqual(s.req("POST", "/api/intent/correct",
                               {"flow": "udp|10.0.1.2|51820|192.0.2.10|19305", "cls": "voice"})[0], 200)
        self.assertEqual(s.req("POST", "/api/intent/correct", {"ip": "10.0.1.2", "cls": "nope"})[0], 422)
        self.assertEqual(s.req("POST", "/api/intent/correct", {"cls": "voice"})[0], 422)
        self.assertEqual(s.req("POST", "/api/intent/cancel", {"action_id": "a1"})[0], 200)
        self.assertEqual(s.req("POST", "/api/intent/cancel", {"action_id": "a b;"})[0], 422)
        kinds = [s.intents.get_nowait()["kind"] for _ in range(2)]
        self.assertEqual(kinds, ["correct", "cancel"])

    def test_rate_limit(self):
        s = Running(self)
        codes = [s.req("POST", "/api/intent/cancel", {"action_id": "a1"})[0] for _ in range(11)]
        self.assertEqual(codes[:10], [200] * 10)
        self.assertEqual(codes[10], 429)

    def test_host_header_mismatch(self):
        s = Running(self)
        self.assertEqual(s.req("GET", "/api/state", headers={"Host": "evil.example"})[0], 421)
        self.assertEqual(s.req("GET", "/api/state", headers={"Host": "localhost:8080"})[0], 200)
        self.assertEqual(s.req("GET", "/api/state", headers={"Host": "127.0.0.1:1"})[0], 200)

    def test_no_cors_headers(self):
        s = Running(self)
        c = http.client.HTTPConnection("127.0.0.1", s.srv.server_address[1])
        c.request("GET", "/api/state", headers={"Origin": "http://evil.example"})
        r = c.getresponse()
        r.read()
        self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))

    def test_lan_mode_requires_token(self):
        """Non-loopback logic, exercised on loopback via the Api object (no LAN IP in tests)."""
        s = Running(self, token="s3cret-token")
        api = s.srv.api
        api.loopback = False
        api.host = "127.0.0.1"
        self.assertEqual(s.req("GET", "/")[0], 200)                 # static page: no token
        self.assertEqual(s.req("GET", "/app.js")[0], 200)
        self.assertEqual(s.req("GET", "/api/state")[0], 401)
        self.assertEqual(s.req("GET", "/api/events")[0], 401)
        self.assertEqual(s.req("POST", "/api/intent/cancel", {"action_id": "a1"})[0], 401)
        bad = {"Authorization": "Bearer nope"}
        self.assertEqual(s.req("GET", "/api/state", headers=bad)[0], 401)
        good = {"Authorization": "Bearer s3cret-token"}
        self.assertEqual(s.req("GET", "/api/state", headers=good)[0], 200)
        self.assertEqual(s.req("POST", "/api/intent/cancel", {"action_id": "a1"}, good)[0], 200)
        self.assertEqual(s.req("GET", "/api/state", headers={"Host": "other", **good})[0], 421)

    def test_explicit_token_is_not_written_to_a_file(self):
        s = Running(self, token="abc")
        self.assertEqual(s.srv.token_path, "")

    def test_no_external_urls_in_ui(self):
        for name in ("index.html", "style.css", "app.js"):
            with open(os.path.join(UI, name), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("http://", text.replace("http://127", ""), name)
            self.assertNotIn("https://", text, name)
            self.assertNotIn("//cdn", text, name)
        with open(os.path.join(UI, "index.html"), encoding="utf-8") as f:
            self.assertNotIn("style=", f.read())      # CSP default-src 'self' blocks inline styles


if __name__ == "__main__":
    unittest.main()
