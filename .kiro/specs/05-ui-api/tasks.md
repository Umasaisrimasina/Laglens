# 05 UI and intent API: tasks (depends on 01; uses 04's State when integrated)

Wave A (parallel): 1, 3. Wave B: 2, 4. Wave C: 5.

- [ ] 1. `ui/server.py` endpoints + token (generated at start with `secrets.token_urlsafe(32)`, written to a 0600 file under the run directory, path printed once; config has no token field) + rate limit + validation + tests (no token → 401 when not localhost; non-loopback bind without a token → refuses to start; mismatched Host → 400/421; bad IP → 422; third boost → 409). _Req 1, 2_
  - _Note (P3 review #7):_ the daemon passes `token=None` to `server.serve` to mean "server generates the token"; `LAGLENS_TOKEN` stays an accepted explicit override (the daemon passes its value instead). A non-loopback bind with neither is refused.
- [ ] 2. Replay mode (`--replay fixtures/sample_decisions.jsonl`) building State from log events + test. _Req 5_
- [ ] 3. `ui/style.css` + `ui/index.html` skeleton per `docs/10_UI_STYLE.md` (header, grid, tables, feed, forms). _Req 4_
- [ ] 4. `ui/app.js`: polling, canvas line charts (black line, grey grid), countdowns, form posts with the token. _Req 3_
- [ ] 5. Wire into the daemon (state snapshot + intent queue) + a test that a boost via the API produces `intent` + `action` events. _Req 1, 6_
