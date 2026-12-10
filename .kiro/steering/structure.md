---
inclusion: always
---
# Structure and reusable components

**Read `INDEX.md` first** to find files; don't search the whole repo. When you add, move or rename a file, **update `INDEX.md` in the same task**.

```
laglens/core/      contracts.py config.py shell.py decisionlog.py validate.py   ← reused by everything
laglens/parsers/   tc.py iw.py conntrack.py ping.py iperf3.py irtt.py           ← pure functions, reused by daemon + analysis
laglens/metrics/   stats.py (percentiles, jitter, loss, jain, settle_time, rpm) ← reused by daemon, UI, analysis
laglens/net/       commands.py (tc/nft/iw/ip command builders + undo, pure)     ← reused by enforcer, deploy, lab
laglens/sense/     collector.py
laglens/brain/     estimator.py classifier.py locator.py report.py
laglens/act/       probe.py enforcer.py policy.py verify.py
laglens/daemon.py  laglens/__main__.py
laglens/ui/        server.py index.html style.css app.js
scenarios/         runner.py + S1.json … S5.json + F.json (one runner for lab AND real home)
lab/  deploy/  clients/  ml/  analysis/  tests/  results/  configs/  fixtures/
```

## Reuse rules
- **Parsers, metrics and command builders are pure functions.** No I/O inside them, so they are reused and tested once.
- Never duplicate a formula. Latency, jitter, Jain, settle time and RPM live only in `laglens/metrics/stats.py`.
- Never hand-write a `tc`/`nft` string outside `laglens/net/commands.py`.
- The scenario runner is used both by `lab/run_matrix.sh` and by the real-home runs (only the config differs).
- Contracts (`laglens/core/contracts.py`) and the config/log formats are **fixed** by `docs/02`. If a change is unavoidable, update `docs/02` in the same commit and note it in `HANDOFF.md`.
