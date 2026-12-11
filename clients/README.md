# Client kit: one command per role

Scripts for the devices in `docs/12_TEST_DEVICE_KIT.md`. Each role has a `.sh` (Mac, Linux)
and a `.ps1` (Windows PowerShell 5+). They only generate traffic and write files. They never
change network settings and hold no credentials.

`SERVER` is the iperf3/ping target on the gateway side (the LagLens PC VM or lab server).
Start the server once on that side: `iperf3 -s -D`.

| Role | Device (docs/12) | What it does | Output (in OUTDIR, default `out`) |
|---|---|---|---|
| call | MacBook | call-like probe every 20 ms (ping; irtt with `USE_IRTT=1`) | `call_rtt.txt` (one RTT ms per line) |
| download | Vivobook, phones | `iperf3 -R` bulk download, optional rate cap | `download.json` |
| video | phones | DASH-like chunks, 4M every 4 s | `video_chunks.log`, `video_chunk_last.json` |
| game | Galaxy Book | UDP, ~60 pps of 100 B both ways (`--bidir`, iperf3 3.7+) | `game.json` |

## Commands

```
# Mac / Linux
clients/role_call.sh      SERVER SECONDS [OUTDIR]       # sudo for a true 20 ms interval
RATE=20M clients/role_download.sh SERVER SECONDS [OUTDIR]
CHUNK=4M clients/role_video.sh    SERVER SECONDS [OUTDIR]
clients/role_game.sh      SERVER SECONDS [OUTDIR]

# Windows (once per window: Set-ExecutionPolicy -Scope Process Bypass)
.\role_call.ps1     -Server 192.0.2.10 -Seconds 150
.\role_download.ps1 -Server 192.0.2.10 -Seconds 150 [-Rate 20M]
.\role_video.ps1    -Server 192.0.2.10 -Seconds 150 [-Chunk 4M]
.\role_game.ps1     -Server 192.0.2.10 -Seconds 150
```

SECONDS is 1 to 600. `192.0.2.10` is a documentation address: use the real server IP from
the test-day sheet (kept in `configs/home_pc.local.json`, never committed).

## Install

- **Windows:** iperf3 (official build from iperf.fr) unzipped to `C:\tools\iperf3`, or on PATH.
  The call role needs nothing else (it uses .NET ping, 1 ms resolution).
- **Mac:** `brew install iperf3`. Optional `irtt` (`go install github.com/heistp/irtt/cmd/irtt@latest`).
- **Linux:** `sudo apt install iperf3 iputils-ping`.

## Mobile data (D17)

On a SIM WAN always cap the load: `RATE=20M` / `-Rate 20M`, short `SECONDS` (about 120).
The runner enforces the 2 GB per SIM per day budget; the scripts do not.

## Not verified yet

The `.sh` scripts were syntax-checked and the call role was run against loopback on macOS.
The `.ps1` scripts and the end-to-end roles on real devices are verified on test day.
