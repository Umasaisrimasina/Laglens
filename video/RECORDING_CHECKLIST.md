# Recording checklist (about 30 minutes)

Nothing is recorded yet (`video/clips/` does not exist, no clip exists). Record on the Mac (QuickTime or OBS), 1080p, browser zoom 125 %. Save to `video/clips/` (git-ignored; never commit a video). Each montage shot is 5 to 8 s; trim to about 5 s in the edit.

Commands below were checked against `laglens/__main__.py`, `laglens/ui/server.py`, `laglens/ui/replay.py`, `lab/demo.sh` and `fixtures/sample_decisions.jsonl`. Anything not verified is marked UNVERIFIED.

## Before you start (D16)

- Synthetic names only: the fixture uses RFC 5737 IPs and role names. Never show `configs/*.local.json`, a real IP, MAC, SSID or device name. Crop or blur if one appears.
- Mask the dashboard token (type it into the token box, which is a password field; never paste it in a terminal that is on screen). Replay needs no token.
- Close other tabs, notifications and the terminal history.
- Terminal font large (18 pt or more). One window on screen at a time.

## Replay setup (M1, M6, and the fallback B1)

Replay is read-only: it shows a recorded `decisions.jsonl`, needs no root, and rejects boost and correct (the page shows the final state only). From the repo root:

```
python3 -m laglens --replay fixtures/sample_decisions.jsonl --port 8080
```

Equivalent: `python3 -m laglens.ui.server --replay fixtures/sample_decisions.jsonl --port 8080` (both flags exist; `--seconds N` stops it after N s). Open `http://127.0.0.1:8080/`. The fixture is labelled SYNTHETIC EXAMPLE in its Lag Report text; keep that visible or caption it. For a real run's decisions use `results/demo_<stamp>/<date>/emulated/<scenario>/laglens/run1/decisions.jsonl` (made by `sudo ./lab/demo.sh` on the VM, which opens this same replay at the end).

## Shots

| Shot | File name (`video/clips/`) | Command | Show on screen | Length |
|---|---|---|---|---|
| M1 | M1_verdict_report.mp4 | Replay command above | Verdict badge LINE_DOWN, then the Lag Report sentence ("Your call lagged (+182 ms). Cause: ...") in the feed, and the action row | 6 s |
| M2 | M2_boost_countdown_expiry.mp4 | Needs the LIVE dashboard (replay cannot POST). On the VM: `sudo ./lab/testbed.sh up`, then `sudo ip netns exec ll-rtr env PYTHONPATH=$PWD python3 -m laglens --config configs/lab.json --seconds 300` (how `lab/testbed.sh` starts it). Browser access to the dashboard inside the `ll-rtr` namespace is UNVERIFIED. | Type a synthetic IP (for example 10.0.1.2) and 1 min into the Boost form, press Boost, show the countdown in the boosts list, then the expiry. Use 1 minute for the take and speed up the middle in the edit. Fallback: replay the fixture, which shows an active boost with its remaining time (no live countdown) | 8 s |
| M3 | M3_class_correction.mp4 | Same live daemon as M2 (the Correct form posts to `/api/intent/correct`) | Enter a flow key or IP, pick a class (for example voice), press Correct; show the classify event with its confidence. Fallback: the `classify` row in replay (voice, confidence 0.9) | 6 s |
| M4 | M4_rollback_or_safe_mode.mp4 | Safe mode: `python3 -m laglens --config configs/lab.json --dry-run --safe-mode` (flag exists, applies safe mode and exits). Rollback: no command forces one; show a `verify` event with outcome `rollback` if a lab run produced one, otherwise show safe mode | Terminal output plus the decision log line `safe_mode`; or the verify row. State the choice in the caption | 6 s |
| M5 | M5_reset_no_trace.mp4 | On the VM after a laglens run: `sudo ip netns exec ll-rtr env PYTHONPATH=$PWD python3 -m laglens --config configs/lab.json --reset`, then `sudo ip netns exec ll-rtr tc qdisc show` and `sudo ip netns exec ll-rtr nft list tables` | Before: LagLens qdiscs and `inet laglens` present. After `--reset`: no cake or ingress qdisc, no `inet laglens`. The daemon does not print "NO_TRACE_OK"; add that text as an edit caption only after the empty output is visible | 8 s |
| M6 | M6_probe_level.mp4 | `python3 -m laglens --replay fixtures/sample_decisions.jsonl --port 8080` and look at the Level badge (ADDON in the fixture). To force another level on a live or dry run: `python3 -m laglens --config configs/lab.json --dry-run --once --level PARTIAL` (`--level` exists; choices FULL, PARTIAL, ADDON, DIAGNOSE) | Level badge and the Wi-Fi advice sentence if a WIFI_STATION verdict is in the log. Caption "Wi-Fi: locate and advise (PARTIAL), airtime control needs AP support". No airtime demo is faked | 6 s |

## Main clips, only if missing

| Clip | File name | Command | Show | Length |
|---|---|---|---|---|
| C1 hook | C1_hook_freeze.mp4 | none (phone or screen recording of a call freezing while a download runs; synthetic call, no real names) | A frozen call, then the download progress bar | 10 s |
| C5 S1 | C5_s1_dashboard.mp4 | VM: `sudo ./lab/demo.sh --scenarios S1` (EMULATED; creates `results/demo_<stamp>/`, then serves the replay on port 8080, `--no-dashboard` skips it) | Dashboard with the Verdict, queue and throughput panels next to the terminal | 25 s |
| C6 S2 | C6_s2_drop_or_boost.mp4 | VM: `sudo ./lab/demo.sh --scenarios S2` | Dashboard and terminal; the rate follows the 100 to 20 Mbps drop | 15 s |

Check with `./lab/demo.sh --dry-run` first (no root needed; prints the plan). Add the EMULATED label as an on-screen caption. C7_setup_wide is optional B-roll and is not used in the 2:40 timings.

## After recording

- File names exactly as in the tables; frame check that no real name, IP, MAC or token is visible.
- `git status` must not list any video file (`video/clips/`, `*.mp4`, `*.mov` are ignored).
- Total time: set up 5 min, M1 to M6 about 15 min, C1/C5/C6 if missing about 10 min.
