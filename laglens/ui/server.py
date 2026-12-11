"""Dashboard HTTP API (docs/02 section 7, docs/09 T1). Stdlib only.

Access: loopback needs no token for reads. A non-loopback bind needs
`Authorization: Bearer <token>` on every request except the static page and its assets.
The Host header must match the bound address (DNS rebinding), CORS stays off, POSTs are
rate limited, intents go to a queue the daemon consumes.

Token (spec 05 task 1): `token=None` means the server generates one with
secrets.token_urlsafe(32), writes it to a 0600 file in the run directory and prints the
path once. A non-empty string is an explicit override (LAGLENS_TOKEN). An empty string on a
non-loopback bind is refused.
"""
from __future__ import annotations

import argparse
import hmac
import ipaddress
import json
import os
import queue
import re
import secrets
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from laglens.core import validate
from laglens.core.contracts import ActionKind

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/app.js": ("app.js", "application/javascript; charset=utf-8")}
RATE_LIMIT = 10                 # POSTs per window
RATE_WINDOW_S = 60.0
MAX_BODY = 4096
JITTER_WINDOW_S = 10.0
PENDING_BOOST_S = 10.0          # how long a queued boost counts toward the limit
TOKEN_FILE = "dashboard.token"
_ID_RE = re.compile(r"[A-Za-z0-9_.-]{1,32}")
_HOST_RE = re.compile(r"^(\[[^\]]+\]|[^:]+)(:\d{1,5})?$")


class ServerError(Exception):
    pass


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def jain(values):
    """Jain's index over per-host throughput: (sum x)^2 / (n * sum x^2)."""
    xs = [v for v in values if v > 0]
    if not xs:
        return 1.0
    return round(sum(xs) ** 2 / (len(xs) * sum(x * x for x in xs)), 4)


class Api:
    """Holds what the handlers share: state, log, intent queue, token, rate limit, history."""

    def __init__(self, state, log, intents, host, token, max_boosts=2, read_only=False,
                 ack_wait_s=0.0):
        self.state, self.log, self.intents = state, log, intents
        self.host, self.token = host, token
        self.loopback = is_loopback(host)
        self.max_boosts = max_boosts
        self.read_only = read_only
        self.ack_wait_s = ack_wait_s
        self.lock = threading.Lock()
        self.posts = {}                      # client address -> deque of POST times
        self.pending = {}                    # ip -> monotonic time a boost was queued
        self.hist = {}                       # "wan:x" / "dev:x" -> deque[(ts, rtt)]
        self.hist_ts = None

    # ---- auth and limits ------------------------------------------------
    def host_ok(self, header):
        if not header:
            return False
        m = _HOST_RE.match(header)
        if not m:
            return False
        name = m.group(1).strip("[]").lower()
        if self.loopback:
            return name == "localhost" or is_loopback(name)
        return name == self.host.strip("[]").lower()

    def token_ok(self, header):
        if not self.token:
            return False
        if not header or not header.startswith("Bearer "):
            return False
        return hmac.compare_digest(header[7:].encode(), self.token.encode())

    def rate_ok(self, client=""):
        """RATE_LIMIT POSTs per window for each client address."""
        now = time.monotonic()
        with self.lock:
            q = self.posts.setdefault(client, deque())
            while q and now - q[0] > RATE_WINDOW_S:
                q.popleft()
            if len(q) >= RATE_LIMIT:
                return False
            q.append(now)
            for k in [k for k, v in self.posts.items() if not v]:   # drop idle clients
                del self.posts[k]
            return True

    def origin_ok(self, origin, host_header):
        """A browser sends Origin on cross-site POSTs. No Origin (curl, scripts) is fine;
        a present one must name the same host:port the request was sent to."""
        if origin is None:
            return True
        m = re.match(r"^https?://([^/]+)/?$", origin)
        return bool(m) and bool(host_header) and m.group(1).lower() == host_header.lower()

    # ---- state ----------------------------------------------------------
    def _track(self, st):
        """Keep ~10 s of RTT per probe target to compute jitter."""
        ts = getattr(st, "ts", 0.0)
        sample = getattr(st, "sample", None)
        if sample is None or ts == self.hist_ts:
            return
        self.hist_ts = ts
        for key, rtt in [("wan:" + n, w.rtt_ms) for n, w in sample.wans.items()] + \
                        [("dev:" + n, d.rtt_ms) for n, d in sample.devices.items()]:
            h = self.hist.setdefault(key, deque())
            if rtt is not None:
                h.append((ts, rtt))
            while h and ts - h[0][0] > JITTER_WINDOW_S:
                h.popleft()

    def _jitter(self, key):
        h = list(self.hist.get(key, ()))
        if len(h) < 2:
            return 0.0
        return round(sum(abs(b[1] - a[1]) for a, b in zip(h, h[1:])) / (len(h) - 1), 2)

    def snapshot(self):
        st = self.state
        view = getattr(st, "view", None)
        if view is not None:                       # replay mode: prebuilt
            out = dict(view)
            out["reports"] = self._reports(limit=20)
            return out
        with self.lock:
            self._track(st)
            return self._build(st)

    def _reports(self, limit=20):
        out = []
        for e in reversed(self.log.tail(500)):
            if e.get("type") == "verify" and e.get("report"):
                out.append(f"{time.strftime('%H:%M', time.localtime(e['ts']))} \u00b7 {e['report']}")
                if len(out) >= limit:
                    break
        return out

    def _build(self, st):
        sample = getattr(st, "sample", None)
        rates = getattr(st, "rates", {}) or {}
        ts = getattr(st, "ts", 0.0)
        wans, devices, queues, host_down = [], [], [], {}
        cpu = 0.0
        if sample is not None:
            cpu = sample.cpu_percent
            for n, w in sample.wans.items():
                wans.append({"name": n, "rx_mbps": round(w.rx_bps / 1e6, 3),
                             "tx_mbps": round(w.tx_bps / 1e6, 3), "rtt_ms": w.rtt_ms,
                             "jitter_ms": self._jitter("wan:" + n),
                             "loss_pct": round(w.loss * 100, 1),
                             "down_kbit": rates.get((n, "down"), 0),
                             "up_kbit": rates.get((n, "up"), 0)})
            classes = {}
            for f in sample.flows:
                if f.cls:
                    c = classes.setdefault(f.lan_ip, {})
                    c[f.cls] = c.get(f.cls, 0) + 1
                host_down[f.lan_ip] = host_down.get(f.lan_ip, 0.0) + f.kbps_down
            for n, d in sample.devices.items():
                devices.append({"name": n, "ip": d.ip, "rtt_ms": d.rtt_ms,
                                "jitter_ms": self._jitter("dev:" + n),
                                "loss_pct": round(d.loss * 100, 1),
                                "classes": classes.get(d.ip, {})})
            for iface, tins in sample.tins.items():
                for t in tins:
                    queues.append({"iface": iface, "tin": t.name,
                                   "avg_delay_ms": round(t.avg_delay_us / 1000.0, 2),
                                   "peak_delay_ms": round(t.peak_delay_us / 1000.0, 2),
                                   "backlog_kb": round(t.backlog_bytes / 1000.0, 1),
                                   "drops": t.drops})
        v = getattr(st, "verdict", None)
        verdict = {"kind": "NONE", "target": "", "confidence": 0, "metric_ms": 0}
        if v is not None:
            verdict = {"kind": v.kind.value, "wan": v.wan, "target": v.target,
                       "confidence": v.confidence, "metric_ms": v.metric_ms}
        pending = set(getattr(st, "pending", ()) or ())
        actions, boosts = [], []
        for a in list(getattr(st, "actions", ()) or ()):
            left = max(0.0, a.created_ts + a.ttl_s - ts) if a.ttl_s else None
            target = a.params.get("ip") or a.params.get("wan") or ""
            if a.kind == ActionKind.BOOST:
                boosts.append({"id": a.id, "ip": a.params.get("ip", ""),
                               "expires_in_s": round(left or 0)})
                state = "ACTIVE"
            else:
                state = "VERIFYING" if a.id in pending else "KEPT"
            actions.append({"id": a.id, "kind": a.kind.value, "target": target,
                            "ttl_s": a.ttl_s, "state": state,
                            "expires_in_s": None if left is None else round(left)})
        return {"ts": ts, "phase": getattr(st, "phase", ""), "level": getattr(st, "level", ""),
                "safe_mode": getattr(st, "phase", "") == "SAFE",
                "wans": wans, "devices": devices, "queues": queues,
                "fairness": {"jain_hosts_down": jain(v for v in host_down.values() if v > 100)},
                "verdict": verdict, "actions_active": actions, "boosts": boosts,
                "reports": self._reports(), "cpu_percent": cpu}

    def boost_slots_used(self, snap):
        """Active boosts plus ones queued but not yet visible in the state."""
        live = {b["ip"] for b in snap.get("boosts", [])}
        now = time.monotonic()
        with self.lock:
            for ip in [i for i, t in self.pending.items() if i in live or now - t > PENDING_BOOST_S]:
                del self.pending[ip]
            return live | set(self.pending)

    # ---- intents --------------------------------------------------------
    def intent(self, name, body):
        """Returns (status, payload)."""
        if self.read_only:
            return 403, {"error": "replay mode is read only"}
        if not isinstance(body, dict):
            return 422, {"error": "body must be a JSON object"}
        try:
            if name == "boost":
                ip = validate.ip(body.get("ip"))
                minutes = validate.minutes(body.get("minutes"))
                used = self.boost_slots_used(self.snapshot())
                if ip in used:
                    return 409, {"error": f"{ip} already boosted"}
                if len(used) >= self.max_boosts:
                    return 409, {"error": f"at most {self.max_boosts} active boosts"}
                with self.lock:
                    self.pending[ip] = time.monotonic()
                self.intents.put({"kind": "boost", "ip": ip, "minutes": minutes})
                return 200, {"queued": True, "ip": ip, "minutes": minutes,
                             "action_id": self._wait_boost_id(ip)}
            if name == "correct":
                cls = validate.cls(body.get("cls"))
                if ("flow" in body) == ("ip" in body):
                    raise ValueError("give exactly one of flow or ip")
                it = {"kind": "correct", "cls": cls}
                if "flow" in body:
                    it["flow"] = validate.flow_key(body["flow"])
                else:
                    it["ip"] = validate.ip(body["ip"])
                self.intents.put(it)
                return 200, {"queued": True}
            if name == "cancel":
                aid = body.get("action_id")
                if not isinstance(aid, str) or not _ID_RE.fullmatch(aid):
                    raise ValueError(f"invalid action_id: {aid!r}")
                self.intents.put({"kind": "cancel", "id": aid})
                return 200, {"queued": True, "action_id": aid}
        except ValueError as e:
            return 422, {"error": str(e)}
        return 404, {"error": "not found"}

    def _wait_boost_id(self, ip):
        end = time.monotonic() + self.ack_wait_s
        while time.monotonic() < end:
            for b in self.snapshot().get("boosts", []):
                if b["ip"] == ip:
                    return b["id"]
            time.sleep(0.1)
        return None


def _make_handler(api):
    class Handler(BaseHTTPRequestHandler):
        server_version = "LagLens"
        timeout = 10                            # a stalled client must not hold a thread
        sys_version = ""

        def log_message(self, fmt, *args):      # never log request lines
            pass

        def _send(self, status, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'")
            self.end_headers()
            self.wfile.write(data)

        def _err(self, status, msg):
            self._send(status, {"error": msg})

        def _gate(self, static):
            """Host check, then auth. Returns True when the request may continue."""
            if not api.host_ok(self.headers.get("Host")):
                self._err(421, "Host header does not match the bound address")
                return False
            if not api.loopback and not static and not api.token_ok(
                    self.headers.get("Authorization")):
                self._err(401, "bearer token required")
                return False
            return True

        def do_GET(self):
            try:
                url = urlsplit(self.path)
                static = STATIC.get(url.path)
                if not self._gate(static is not None):
                    return
                if static:
                    with open(os.path.join(HERE, static[0]), "rb") as f:
                        self._send(200, f.read(), static[1])
                elif url.path == "/api/state":
                    self._send(200, api.snapshot())
                elif url.path == "/api/events":
                    q = parse_qs(url.query).get("since", ["0"])[0]
                    try:
                        since = float(q)
                    except ValueError:
                        return self._err(422, "since must be a number")
                    self._send(200, {"events": api.log.since(since)})
                else:
                    self._err(404, "not found")
            except Exception as e:           # a UI error must never reach the daemon
                self._safe_500(e)

        def do_POST(self):
            try:
                if not self._gate(False):
                    return
                url = urlsplit(self.path)
                prefix = "/api/intent/"
                if not url.path.startswith(prefix) or url.path[len(prefix):] not in (
                        "boost", "correct", "cancel"):
                    return self._err(404, "not found")
                if not api.origin_ok(self.headers.get("Origin"), self.headers.get("Host")):
                    return self._err(403, "cross-origin request refused")
                ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if ctype != "application/json":
                    return self._err(415, "Content-Type must be application/json")
                if not api.rate_ok(self.client_address[0]):
                    return self._err(429, "rate limit: 10 POSTs per minute")
                try:
                    n = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    return self._err(411, "Content-Length required")
                if n < 0 or n > MAX_BODY:
                    return self._err(413, "body too large")
                try:
                    body = json.loads(self.rfile.read(n) or b"null")
                except ValueError:
                    return self._err(422, "body is not valid JSON")
                status, payload = api.intent(url.path[len(prefix):], body)
                self._send(status, payload)
            except Exception as e:
                self._safe_500(e)

        def _safe_500(self, e):
            try:
                api.log.write("error", where="ui.server", message=f"{type(e).__name__}: {e}")
                self._err(500, "internal error")
            except Exception:
                pass

        def _no(self):
            self._err(405, "method not allowed")

        do_PUT = do_DELETE = do_PATCH = _no

    return Handler


def write_token_file(directory, token):
    """Write the token with mode 0600 (created with that mode, never wider)."""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, TOKEN_FILE)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token + "\n")
    os.chmod(path, 0o600)
    return path


def make_server(state, log, intents, host="127.0.0.1", port=8080, token=None, *,
                run_dir=None, max_boosts=2, read_only=False, ack_wait_s=0.0, out=print):
    """Build (not start) the server. Attributes: .token, .token_path, .api."""
    if token == "" and not is_loopback(host):
        raise ServerError(f"refusing to bind {host!r} without a token")
    token_path = ""
    if token is None:
        token = secrets.token_urlsafe(32)
        run_dir = run_dir or os.path.dirname(getattr(log, "path", "") or "") or "."
        token_path = write_token_file(run_dir, token)
        out(f"laglens: dashboard token file {token_path} (mode 0600)")
    api = Api(state, log, intents if intents is not None else queue.Queue(), host, token,
              max_boosts=max_boosts, read_only=read_only, ack_wait_s=ack_wait_s)
    srv = ThreadingHTTPServer((host, port), _make_handler(api))
    srv.daemon_threads = True
    srv.api, srv.token, srv.token_path = api, token, token_path
    return srv


def serve(state, log, intents, host="127.0.0.1", port=8080, token=None, **kw):
    """Blocking. Meant for a daemon thread; never raises (errors go to the decision log)."""
    try:
        srv = make_server(state, log, intents, host, port, token, **kw)
    except (ServerError, OSError) as e:
        try:
            log.write("error", where="ui.server", message=f"dashboard not started: {e}")
        except Exception:
            pass
        return
    try:
        srv.serve_forever()
    except Exception as e:
        log.write("error", where="ui.server", message=f"{type(e).__name__}: {e}")
    finally:
        srv.server_close()


def main(argv=None) -> int:
    from laglens.ui import replay
    p = argparse.ArgumentParser(prog="laglens.ui.server")
    p.add_argument("--replay", required=True, help="decisions.jsonl to show")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--seconds", type=float, help="exit after N seconds")
    a = p.parse_args(argv)
    return replay.run(a.replay, a.host, a.port, a.seconds)


if __name__ == "__main__":
    sys.exit(main())
