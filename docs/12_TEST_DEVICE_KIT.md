# 12 · Test-device kit and test-day runbook

Uma builds; **Kesav helps on test day** by running devices. The client scripts (`clients/`) are written in spec 06 task 7. This doc says what to install and how the day runs.

## 1. Devices and roles

| Device | Owner | Role(s) | OS |
|---|---|---|---|
| PC (i7-8700, Ubuntu) | Uma | **LagLens gateway** + dashboard + iperf3/irtt servers for the lab | Ubuntu 24.04 |
| MacBook M5 | Uma | **Call** client (Meet/Zoom + call probe), Kiro, screen recording | macOS |
| Galaxy Book5 360 | Kesav | **Game** client (UDP game-like role) + a real game if installed | Windows 11 |
| Vivobook 16X | Kesav | **Download** client (iperf3 -R / big file) | Windows 11 |
| Phones (2–3) | both | WAN via USB tethering (one); **video** client (YouTube) and a second download (others) | Android/iOS |
| ESP32-S3 | Uma | **Slow 802.11b station / IoT** (S4) | firmware sketch |
| Borrowed AP / ALFA (if D3) | — | FULL-level Wi-Fi | OpenWrt / Linux |

## 2. What to install (do this on Thu, before test day)

**Windows laptops (Galaxy Book, Vivobook):**
1. Install git, or copy the `clients/` folder from a USB stick or `git clone`.
2. **iperf3 for Windows**: the official Windows build listed on iperf.fr. Unzip it to `C:\tools\iperf3`.
3. **irtt** Windows binary (GitHub releases of the irtt project), if spec 06 uses it; otherwise the scripts fall back to `ping`.
4. PowerShell 5+ (built in). Allow local scripts for this session: `Set-ExecutionPolicy -Scope Process Bypass`.
5. Optional: OBS Studio for a second screen recording.

**MacBook:**
- `brew install iperf3`; irtt via Go (`go install github.com/heistp/irtt/cmd/irtt@latest`) or skip it (ping fallback);
- Meet/Zoom;
- **OBS Studio** or QuickTime for screen recording.

**Phones:** USB-C data cable (for tethering); YouTube; Meet/WhatsApp; optionally a network tools app for ping.

**ESP32-S3:** Arduino IDE + ESP32 board package; flash `clients/esp32_slow_station/` (Wi-Fi details in a local `secrets.h`, **git-ignored**).

**Transfer:** everything comes from the repo (`git pull`). No credentials in the scripts.

## 3. Wi-Fi and addresses
- **Topology A:** the ISP router's Wi-Fi, with its DHCP off; the PC hands out `192.168.29.100–200`.
- **Topology C (FULL):** the borrowed AP (2.4 + 5 GHz) or the ALFA in the PC.
- **Reserve IPs** for the client roles in `configs/home_pc.local.json` (git-ignored) so the scenarios can target them.

## 4. Test-day runbook (Fri 12 Dec, 10:00–15:00)

| Time | Step | Who |
|---|---|---|
| 10:00 | Cabling per topology; `deploy/pc_gateway_setup.sh`; every client gets an IP via the PC (`ip neigh` on the PC) | Uma |
| 10:30 | **Smoke:** dashboard opens on the PC; each role script runs for 10 s; data counter noted (D17) | Uma + Kesav |
| 10:45 | **S1 real:** call on the Mac + download on the Vivobook; arms `none`, `laglens`; 3 runs × 2–3 min. **Record:** PC screen (dashboard) + phone video of the setup | Kesav starts/stops roles on cue |
| 11:45 | **S4 Wi-Fi:** the ESP32 slow station downloading + Mac call probe; `none` vs `laglens` (FULL) or locate + advice (PARTIAL); 3 runs. **Record** | Kesav: ESP32 power and the role scripts |
| 12:45 | ☆ **S5** (Topology B): WAN-1 loaded, bulk moves to WAN-2 for new connections; 2 runs | both |
| 13:15 | **Boost demo** for the video: boost the Mac call from the dashboard; countdown; Lag Report lines. **Record** | Uma |
| 13:45 | `deploy/reset.sh`; normal home internet restored; copy the results to the repo (anonymised) and push | Uma |
| 14:00 | Buffer / reruns | both |

**Kesav's one-page cue card:**
1. Join SSID `<test SSID>`.
2. Open PowerShell in `clients\`.
3. On Uma's cue, run `.\role_download.ps1 -Server <PC IP> -Seconds 150` (or `role_game.ps1`, `role_video.ps1`).
4. Stop when told.
5. Never change network settings.
6. Tell Uma if a script errors (read out the last line).

## 5. Recording checklist (for the video)
- [ ] PC screen at 1080p: dashboard full screen, browser zoom 110%, notifications off.
- [ ] Phone on a tripod: wide shot of the PC + laptops + ESP32 (5–10 s clips).
- [ ] A clip of the call freezing **without** LagLens (Mac screen) and smooth **with** it.
- [ ] Boost button + countdown + Lag Report sentence (close-up).
- [ ] Name clips `S1_none_run1.mp4`, `S1_laglens_run1.mp4`, etc. Keep the raw clips **out of git** (`video/raw/` is ignored); upload them to Drive.
