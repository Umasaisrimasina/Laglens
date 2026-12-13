# Recording checklist

Nothing is recorded yet. Lab clips below are EMULATED (netns testbed in the Ubuntu VM) or a replay of a recorded `decisions.jsonl`; caption each one "EMULATED". The current corrected result is **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)**. The `R_` clips in the historical section below came from an earlier failed load-capture attempt with 0.0 Mbps goodput. That attempt is superseded, so those clips may be used only as setup B-roll and must not illustrate the corrected result.

Commands were read from `lab/testbed.sh`, `lab/demo.sh`, `lab/fault_inject.sh`, `laglens/__main__.py`, `laglens/ui/server.py`, `scenarios/runner.py`, `configs/lab.json`. Anything not confirmed from code is marked UNVERIFIED. Each command is short; paste one at a time.

## Earlier failed quick-attempt recording (done 13 Dec, superseded historical reference)

Test: `docs/15_QUICK_REAL_TEST.md`. VM runs `lab/real_quick_orchestrator.sh` (root, in tmux): 4 interleaved runs, none run1, laglens run1, none run2, laglens run2, each 10 s idle + 30 s load with a 10 s pause. It prints a big cue "RUN k · ARM · PRESS ENTER ON LAPTOP NOW". The Galaxy Book (wired behind the gateway) runs `clients/quick_run.ps1` (4 Cloudflare downloads for 30 s, countdown). This is a manual test with no automated gate.

Mac clips (save in `video/clips/`, git-ignored):

| File | What | Length |
|---|---|---|
| R_quick_take.mov | One continuous take of the whole test, dashboard left, VM orchestrator terminal (UTM window) right | about 6 to 8 min |
| R_setup_iphone.mov | iPhone 11 wide shot: Mac, Belkin and Honeywell adapters, Airtel router, Dell DA310u, Galaxy Book | 10 to 15 s |

Steps:

1. Dashboard tunnel, in a Mac terminal (keep it off screen): `ssh -L 8080:127.0.0.1:8080 uma@192.168.64.6`. Open `http://127.0.0.1:8080` in the browser. Token: same as above (token box only, never on screen).
2. Place the browser on the left half and the UTM window (orchestrator in tmux) on the right half. Terminal font 18 pt or more. Hide real IP, MAC, SSID.
3. Film `R_setup_iphone.mov` first (wide, then 2 s on each device).
4. Cmd+Shift+5, Record Selected Portion over both windows, 1080p, microphone none, click Record once. Do not stop until run 4 ends.
5. Start the orchestrator in the VM. At each big cue press Enter on the laptop, so the laptop countdown and the cue are in the same take. Keep the Galaxy Book countdown visible in the iPhone or by a short cut-in if the Mac screen cannot show it.
6. The dashboard is up only while a laglens arm runs (the daemon starts per laglens run). In the none runs it is down (connection error or blank). That is expected: leave it, do not reload in a panic. After a none run, reload the page when the laglens cue appears.
7. Boost demo during laglens run2 (the last laglens run): in the Boost form type the Galaxy Book LAN IP and 1 min (the M2 form), press Boost, show the countdown in the boosts list. If the IP is real, blur it in the edit. Do this once, about 20 s after the load starts.
8. After run 4, wait 5 s, then Cmd+Control+Esc or the menu bar Stop button. Check the file plays and no token or real name shows.

Lab clips still needed, EMULATED label (the user records these on the lab testbed; none confirmed yet): M4 (safe mode, not rollback), M6 (probe level ADDON, airtime not available), C_S2_drop (replay of the S2 run), optional M5 (reset). Segment 5 uses `C_S1_none` and `C_S1_laglens` (lab), not `R_quick_take` (see EDIT_GUIDE). No boost footage exists from the real take (the Boost button showed no confirmation, cause unconfirmed).

## Mac recording

- Cmd+Shift+5, "Record Selected Portion", select the browser or terminal window, 1080p (window about 1920x1080; browser zoom 125 %). Options: Microphone none, Show Mouse Clicks on.
- Save to `video/clips/` on the Mac with the exact names below. That folder is git-ignored (never commit a video).
- Terminal font 18 pt or more. One window on screen. Close notifications and other tabs. Never show `configs/*.local.json`, a real IP, MAC, SSID or token.

## VM prep (once)

On the Mac: `ssh uma@192.168.64.6`, then in the VM:

```
tmux new -s rec
cd /home/uma/Laglens
git pull
```

Leftover server check (must print nothing; a leftover `iperf3 -s -D` breaks `up`):

```
pgrep -af 'iperf3 -s -D'
```

If it prints a line, run `sudo ./lab/testbed.sh down` first, then check again. Do not run `sudo` for the user; he types it in the VM terminal himself.

Plan check, no root, runs nothing:

```
./lab/demo.sh --dry-run
```

## Start the lab (VM)

```
sudo ./lab/testbed.sh up
```

Prints `testbed up: DOWN=100mbit UP=20mbit (EMULATED)`. It also starts `iperf3 -s -D` in `ll-srv`; `down` stops exactly that one.

## Dashboard from the Mac (SSH tunnel)

The dashboard binds `127.0.0.1:8080` (`configs/lab.json`, `dashboard.host/port`). Loopback needs no token for reads. If a token file is written it is `dashboard.token` next to the log (`results/live/`); type it into the page's token box, never in a terminal on screen. On the Mac, in a second terminal:

```
ssh -N -L 8080:127.0.0.1:8080 uma@192.168.64.6
```

Open `http://127.0.0.1:8080/` on the Mac.

### Replay dashboard (verified path, use this for M1, M6 and the S1/S2 clips)

Read-only, no root, rejects boost and correct. In the VM:

```
python3 -m laglens --replay fixtures/sample_decisions.jsonl --port 8080
```

Fixture text is labelled SYNTHETIC EXAMPLE; keep that visible or caption it. For a real lab run, replay its log instead (`demo.sh` writes these):

```
D=$(ls results/demo_*/*/emulated/S1/laglens/run1/decisions.jsonl | tail -1)
python3 -m laglens --replay $D --port 8080
```

### Live daemon (needed for M2 and M3 only)

The daemon must run inside the router namespace. In a second tmux window (`Ctrl-b c`):

```
cd /home/uma/Laglens
sudo ip netns exec ll-rtr env PYTHONPATH=$PWD python3 -m laglens --config configs/lab.json --seconds 600
```

(`lab/testbed.sh` starts it the same way, with `--no-dashboard`; here the dashboard is left on.) The page then lives on loopback inside `ll-rtr`, so the SSH tunnel above does not reach it. UNVERIFIED bridge, needs `socat` in the VM (`sudo apt install -y socat`):

```
S="socat STDIO TCP:127.0.0.1:8080"
sudo socat TCP-LISTEN:8081,bind=127.0.0.1,fork,reuseaddr EXEC:"ip netns exec ll-rtr $S"
```

Then tunnel `-L 8081:127.0.0.1:8081` instead and open `http://127.0.0.1:8081/`. The server checks the Host header against the bound address, so a 421 error is possible; UNVERIFIED. Fallback for M2 and M3 if it fails: replay the fixture and show the boost and `classify` rows (caption "recorded decision log").

## Clips

All files go in `video/clips/`. Lengths are the take; trim in the edit.

### Main clips

| File | What to show | Length | How |
|---|---|---|---|
| C_S1_none.mp4 | Call-probe latency under a 4-flow download with no QoS: latency jumps far above idle. Terminal only, caption "EMULATED, no LagLens" | 25 s | `sudo ./lab/testbed.sh run none` (idle probe 10 s, load 30 s, then `summarize.py` prints the summary). Reading the number on screen: UNVERIFIED output format, check once before filming |
| C_S1_laglens.mp4 | Same scenario with LagLens: latency stays near idle, then the dashboard shows the verdict and the Lag Report line. Terminal first (about 15 s), then browser replay of that run (about 10 s) | 25 s | `sudo ./lab/testbed.sh run laglens` (daemon runs in `ll-rtr`, writes `daemon.log` and `decisions.jsonl` into the new `results/<stamp>-laglens/` dir, then `--reset`). Then replay: `D=$(ls -d results/*-laglens \| tail -1)` and `python3 -m laglens --replay $D/decisions.jsonl --port 8080` |
| C_S2_drop.mp4 | ISP line drops 100 to 20 Mbps while a download runs; the LagLens rate follows it (rate panel / `rate` events), then returns to 100 | 15 s | Full scripted run: `sudo ./lab/demo.sh --scenarios S2 --arms laglens` (S2: step to 20 Mbit at 10 s, back at 40 s; about 80 s; ends with the replay dashboard on port 8080, `--no-dashboard` skips it). Show the dashboard after, trim the wait in the edit. Narration numbers (settle 2.0 s) come from `results_s2ts`, not from this take |

Note: the S1 evidence says LagLens matches a static shaper. Caption C_S1_laglens as "vs no QoS" only.

### Montage clips (5 to 8 s each)

| File | Show | Length | How |
|---|---|---|---|
| M1_verdict_report.mp4 | Verdict badge (LINE_DOWN), then the Lag Report sentence in the feed and the action row | 6 s | Replay of the fixture or a lab log (commands above) |
| M2_boost_countdown_expiry.mp4 | Replay of `fixtures/sample_decisions.jsonl` (one `intent` event, labelled SYNTHETIC EXAMPLE). Caption "Replayed decision log (synthetic example)"; say the live countdown was not recorded. The emulated run logs (`results_s2ts`, `results_f`, `results_n3`) hold no intent or boost events. If not recorded, cut M2 and give its 5 s to M1 and M3 | 5 s | Fixture replay (commands above). A live boost needs the access token saved in the dashboard first (the 13 Dec Boost press showed no confirmation, cause unconfirmed) |
| M3_class_correction.mp4 | Enter a flow key or IP, pick a class (voice), press Correct, show the classify event with its confidence | 6 s | Live daemon (form posts to `/api/intent/correct`). Fallback: the `classify` row in replay (voice, 0.9) |
| M4_rollback_or_safe_mode.mp4 | Safe mode terminal output and the `safe_mode` log line; or a `verify` row with outcome `rollback` if a lab run produced one. Say in the caption which one it is | 6 s | `python3 -m laglens --config configs/lab.json --dry-run --safe-mode` (applies safe mode and exits; dry-run runs no command). No command forces a rollback |
| M5_reset_no_trace.mp4 | Before: LagLens qdiscs and `inet laglens` present. After `--reset`: no cake or ingress qdisc, no `inet laglens`. Add the text "NO_TRACE_OK" as an edit caption only after the empty output is visible: the daemon never prints it (not found in code) | 8 s | With a laglens arm active (`sudo ./lab/testbed.sh arm laglens results 120`), run `sudo ip netns exec ll-rtr tc qdisc show` and `sudo ip netns exec ll-rtr nft list tables`. Then `sudo ip netns exec ll-rtr env PYTHONPATH=$PWD python3 -m laglens --config configs/lab.json --reset`, then the two show commands again. Stop the daemon first with `sudo ./lab/testbed.sh disarm results` if needed (arm DIR must exist: `mkdir -p results`) |
| M6_probe_level.mp4 | Level badge, then caption "Wi-Fi airtime control: not available on this hardware, so LagLens locates the cause and advises (PARTIAL)". Show the advice sentence if a WIFI_STATION verdict is in the log. Do not fake an airtime action | 6 s | Fixture replay (Level badge shows ADDON). Force another level: `python3 -m laglens --config configs/lab.json --dry-run --once --level PARTIAL` (choices FULL, PARTIAL, ADDON, DIAGNOSE). Code: WIFI_STATION airtime action is FULL only, PARTIAL/ADDON give advice only (`laglens/act/policy.py`) |

### Real clips (optional, honest captions)

| File | What | Length | Caption |
|---|---|---|---|
| C1_real_call_stutter.mp4 | A real call stuttering while a download runs, filmed directly on the Airtel router, no gateway | 10 s | "Real home network, no LagLens. The problem only." No LagLens claim, no result |
| C7_setup_wide.mp4 | Wide shot of the hardware setup | 5 s | "Test setup". Optional B-roll, not part of the 2:40 timing |

Blur any real name, SSID, MAC or IP. If neither clip is filmed, say nothing about real-home results.

## Finish (VM)

```
sudo ./lab/testbed.sh down
pgrep -af 'iperf3 -s -D'
```

`down` prints `removed`; the second command must print nothing. Stop the replay and live daemon with Ctrl-C and close the SSH tunnel first.

## After recording

- File names exactly as above; frame check for real names, IPs, MACs, tokens.
- `git status` must list no video file.
- Each `lab/testbed.sh run` takes about 80 s; S2 through `demo.sh` is longer. Budget about 40 minutes with retakes.
