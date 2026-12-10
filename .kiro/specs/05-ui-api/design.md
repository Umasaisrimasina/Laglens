# 05 UI and intent API: design

- `ui/server.py`:
  - `ThreadingHTTPServer` with `serve(state, log, intents_queue, host, port, token)`;
  - `python -m laglens.ui.server --replay FILE --port 8080`.
  - Inputs validated with `core/validate.py`.
  - Auth (D13): token generated with `secrets.token_urlsafe(32)`, written to a 0600 file and printed once; compared with `hmac.compare_digest`; never logged or put in a URL. `app.js` sends it as `Authorization: Bearer`.
  - Access paths: loopback (primary; from Windows via an SSH tunnel to the VM) and LAN-IP bind with token (phone/laptop demos).
  - Intents go to a `queue.Queue` consumed by the daemon loop (no shared mutation).
- `ui/index.html` + `ui/style.css` + `ui/app.js`:
  - polling `/api/state` every 1 s;
  - six small canvas charts (60 s window): internet RTT, jitter, loss, throughput down/up, queue delay (Voice vs Best Effort), Jain;
  - tables for devices, flows by class, active actions;
  - a feed list for Lag Reports;
  - forms for boost (IP + minutes) and correct (flow or IP + class).
- Wireframe and colours: `docs/10_UI_STYLE.md`.
