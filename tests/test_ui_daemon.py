"""A boost sent through the real HTTP API reaches the daemon (spec 05 task 5, R4.4)."""
import http.client
import json
import os
import queue
import tempfile
import threading
import unittest

from laglens import daemon
from laglens.core.decisionlog import DecisionLog
from laglens.core.shell import Shell
from laglens.ui import server
from tests.test_daemon import Fake, cfg, sample


class UiDaemonTest(unittest.TestCase):
    def test_api_boost_yields_intent_and_action_events(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        log = DecisionLog(os.path.join(tmp.name, "d.jsonl"))
        state, intents = daemon.State(), queue.Queue()
        srv = server.make_server(state, log, intents, "127.0.0.1", 0, None,
                                 out=lambda *_: None, max_boosts=2)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        port = srv.server_address[1]
        posted = {}

        def hook(i):
            if i == 2:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                c.request("POST", "/api/intent/boost",
                          body=json.dumps({"ip": "10.0.1.2", "minutes": 30}),
                          headers={"Content-Type": "application/json"})
                r = c.getresponse()
                posted["status"] = r.status
                r.read()

        fake = Fake([sample(t, 10.0) for t in range(8)], hook=hook)
        code = daemon.run(cfg(), collector=fake, shell=Shell(dry_run=True), log=log,
                          sleep=lambda s: None, loops=6, intents=intents, state=state)
        self.assertEqual(code, 0)
        self.assertEqual(posted["status"], 200)
        ev = log.tail(500)
        intent = [e for e in ev if e["type"] == "intent"]
        action = [e for e in ev if e["type"] == "action" and e["kind"] == "boost"]
        self.assertEqual(len(intent), 1)
        self.assertEqual(intent[0]["ip"], "10.0.1.2")
        self.assertEqual(len(action), 1)
        self.assertEqual(action[0]["params"]["ip"], "10.0.1.2")
        # the dashboard state now lists the boost with a countdown
        snap = srv.api.snapshot()
        self.assertEqual([b["ip"] for b in snap["boosts"]], ["10.0.1.2"])
        self.assertGreater(snap["boosts"][0]["expires_in_s"], 0)
        self.assertEqual(snap["level"], "ADDON")


if __name__ == "__main__":
    unittest.main()
