# 05 UI and intent API: requirements

1. THE server SHALL expose `GET /`, `GET /api/state`, `GET /api/events?since=`, `POST /api/intent/boost`, `POST /api/intent/correct`, `POST /api/intent/cancel` (`docs/02` §7).
2. THE server SHALL bind to 127.0.0.1 by default. WHEN bound to another address it SHALL require a bearer token on every POST and on `/api/*`, rate-limit POSTs to 10/min, and return 401/409/422 with a JSON error.
3. THE dashboard SHALL show latency, jitter, loss, throughput, queue delay per tin, and Jain fairness (brief), plus level, current verdict, active actions, boosts with countdown, and the Lag Report feed.
4. THE dashboard SHALL follow `docs/10_UI_STYLE.md`: white/black/grey only, system fonts, plain tables, canvas line charts, no external assets.
5. THE server SHALL support `--replay <decisions.jsonl>` to show a recorded run without root (for development, demo backup and the video).
6. UI errors SHALL never stop the daemon (separate thread; exceptions logged).
