# P6 · Test day with Kesav: real home + Wi-Fi + recording (Fri 12 Dec, 10:00–15:00) · CODE FREEZE 18:00

**Goal:** REAL HOME evidence and all the video clips. Kesav runs the client devices only.

## Ready first
- P5 done.
- Client devices prepared (`docs/12` §2).
- Topology decided (D2).
- Wi-Fi level decided (D3: FULL or PARTIAL).
- The PC's Ubuntu VM (D14; VMware Workstation or VirtualBox, not Hyper-V) has USB passthrough set for the tethered phone / UE300 / ALFA, and a bridged adapter on the PC Ethernet for the LAN.
- `configs/home_pc.local.json` filled in (git-ignored).
- A tripod/phone for filming.

## Requirements
- R6.1 The PC works as the home gateway (`deploy/pc_gateway_setup.sh`); every client gets its IP through the PC.
- R6.2 S1 REAL HOME (label **"REAL HOME (gateway in VM)"**; list VM timing noise as a limitation): none vs laglens, 3 runs × 2–3 min, data usage logged (D17).
- R6.3 S4 Wi-Fi: FULL (airtime action) or PARTIAL (locate + advice), 3 runs.
- R6.4 ☆ S5 two WANs (Topology B), 2 runs.
- R6.5 The boost demo is recorded (C6).
- R6.6 Clips C1–C4, C6, C7 are recorded (`docs/05` §3).
- R6.7 `deploy/reset.sh` restores normal home internet.
- R6.8 Results anonymised, the REAL HOME rows added to REPORT, pushed.
- R6.9 **Code freeze at 18:00:** after this, only results/analysis/docs change. Tag `code-freeze`.

## Steps
Follow the timetable and Kesav's cue card in `docs/12` §4. Keep Kiro open for quick fixes (new chat per fix; give it the failing output only).

## Exit checklist
- [ ] R6.1–R6.9
- [ ] tag `p6-done`
