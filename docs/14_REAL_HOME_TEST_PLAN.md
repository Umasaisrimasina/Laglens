# 14 · REAL HOME test plan (Mac/UTM gateway, Airtel line)

Status: corrected rerun completed 13 Dec 2026. Sections 1 to 12 retain the original pre-run plan for historical context; statements about work still needed describe that earlier planning state.

Current result: **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).** Idle median none/LagLens 20.8/20.8 ms; load p50 100-250/21-27 ms; load p95 220/27 ms; load p99 300/35 ms; added p95 199/6 ms; loss 0.0-0.5%/0.0-0.2%; goodput 38.2/34.3 Mbps. Approximate per-run values are in `FINAL_RESULTS_PLACEHOLDERS.md`. The earlier 0.0 Mbps quick attempt was a failed load capture and is superseded.

This file is self-contained. A reviewer without repo access should be able to approve it, change it, or reject it from this text alone. Every fact that has not been checked on the real hardware is marked **UNVERIFIED**. Numbers from the emulated lab are never real-home numbers and are always labelled **EMULATED**.

Identifier note: real MAC addresses, the Airtel IPv6 prefix and Wi-Fi credentials are masked here on purpose (project rule D16, `docs/09` T16). Full values live only in `configs/home_pc.local.json` (git-ignored). Commands below use `$WAN_IF` and `$LAN_IF` for the two USB interface names.

---

## 1. Purpose, scope and approval questions

**Purpose.** Produce a small set of **REAL HOME** measurements for LagLens (Team Freaks, TELIPORT Season 4, Case Study 3) so the submission can show real traffic crossing the gateway, next to the emulated lab results. If the real test cannot meet the gates in section 7, the submission goes ahead with EMULATED results only and says so.

**In scope.**
- Line-rate measurement of the Airtel 40 Mbps fixed line.
- S1 (large download during a call-like probe), arms `none`, `static`, `laglens`, N runs per arm.
- S3-lite (several wired and Wi-Fi clients at once) if time allows.
- Optional: S5 (second WAN via phone tethering), PARTIAL S4 (a far 2.4 GHz phone as slow station, locate and advise only).

**Out of scope.** FULL S4 (Wi-Fi airtime control: no mt76 AP, no ESP32-S3). Any code change (this plan only lists what is needed, section 6). Pushing, tagging or deploying.

**Approval questions for the reviewer** (details in section 12):
1. Is the topology in section 5 acceptable (Mac UTM VM as gateway, two USB Ethernet adapters passed through, TP-Link router as a LAN switch and 2.4 GHz access point)?
2. Are the gates in section 7 strict enough to call a result REAL HOME, and are the stop rules in section 9 right?
3. The download load needs an iperf3 server on the internet side of the Airtel line (section 6, item B1). Which option is acceptable?
4. Should S2-style line dips, S3-lite, S5 and PARTIAL S4 be attempted, skipped, or cut first if time runs short?
5. Is it acceptable that the S1 goodput of LagLens was 89.8 percent of `none` in the lab (below the 90 percent target) and that LagLens equalled static CAKE in S1? The real test is not expected to change that.

---

## 2. Project context in brief

**What LagLens is.** Software for a Linux home gateway that reduces latency under load. It runs a loop every second:
- **Sense:** collector (tc stats, conntrack flows, active probes).
- **Brain:** classifier (port and packet-rate rules, plus a LightGBM model with abstain), locator (internet down, internet up, Wi-Fi station, home uploader), estimator (tracks the real line rate), policy.
- **Act:** enforcer applies CAKE (`diffserv4`, with an IFB device for the download direction) and nftables marks. A verify step checks whether latency improved and rolls back to static CAKE if not.
- A dashboard and an intent API (boost a device for a time) sit on top. Every decision goes to a JSON-lines decision log.

**Deliverables.** 10-slide deck, 3-minute video, repo. Deadline **UNVERIFIED**: earlier notes say Sun 13 Dec 2026 23:59 IST (portal), the team's internal target is Sun 13 Dec 18:00 IST. The user is to confirm on the portal. Git tag `p4-done` exists.

**Arms compared.**

| Arm | What runs on the gateway |
|---|---|
| `none` | Plain forwarding, no LagLens qdisc (today's behaviour) |
| `static` | Plain CAKE `diffserv4` at `shape_frac` (0.9) of the line rate, no control loop |
| `laglens` | The LagLens daemon (estimator, policy, enforcer, verify) |
| `none-AA` | `none` run twice back to back, to measure the noise floor (optional) |
| `autorate` | cake-autorate baseline. **Not run, not planned for this test.** |

**Verified results so far, all EMULATED** (Linux network namespaces in the Ubuntu VM, line 100/20 Mbps down/up, base RTT 10 ms, N=3 per arm, generator traffic, source files `results_n3/20261212/REPORT.md`, `results_s2ts/20261212/REPORT.md`, `results/ml/report.md`):

| Experiment | none | static CAKE | LagLens |
|---|---|---|---|
| S1 added latency p95 (ms) | 493 | about 0 (-1.0) | about 0 (-1.0) |
| S1 goodput (Mbps) | 95.5 | 85.8 | 85.8 (89.8 percent of none, target was 90) |
| S2 (100 to 20 Mbps drop, timestamped) settle time | never settles (3/3) | never settles (3/3) | 2.0 s |
| S2 added latency p95 after the drop (ms) | 498.9 | 499.8 | 0.1 |
| S2 goodput (Mbps) | 49.6 | 45.8 | 30.7 |

- ML (6-fold leave-one-session-out on generator traffic): LightGBM macro-F1 0.871 versus rules 0.458. Without the `remote_port` feature LightGBM drops to 0.595, so the lead rests mostly on the port.
- Added latency is slightly negative for static and LagLens in S1 (idle median 11.2 ms versus about 13 ms for `none`). Cause UNVERIFIED.
- In S1, LagLens equals static CAKE: no S1 advantage. In S2 the latency gain costs about 33 percent goodput against static.
- **At the time this plan was written:** S3 to S7 emulated N=3, the autorate arm and a simultaneous up+down upload estimator test had not run. The later corrected REAL HOME rerun is recorded at the top of this file and remains separate from these EMULATED results.

---

## 3. Device inventory

| Device | Role in this test | Notes |
|---|---|---|
| MacBook Air M5, 16 GB | **Gateway host.** Runs the UTM Ubuntu VM (QEMU backend, hostname `uma-QEMU-Virtual-Machine`, user `uma`, repo `/home/uma/Laglens`, system Python 3.14, `.venv-ml` Python 3.12). Also dashboard viewer, screen recording | Runs `caffeinate -dimsu` during tests. Cannot also be a test client |
| Galaxy Book5 360 (Intel Core Ultra 7, Windows) | Client: game role and/or call probe, wired or Wi-Fi | Built-in Ethernet **UNVERIFIED** |
| Vivobook 16X K3605VC (Windows) | Client: download role, wired | Built-in Ethernet **UNVERIFIED** |
| Dell Pro 32 Plus 4K USB-C hub monitor P3225QE | USB-C hub for the Mac. Its RJ45 LAN is the **Mac's own management link**; USB-A ports carry the Honeywell adapter | The monitor's own LAN device must never be attached to the VM |
| Belkin INC001 USB-C Ethernet + Charge | **WAN adapter** of the gateway, direct on a Mac USB-C port, passed to the VM | r8152, 1000 full |
| Honeywell HC000026 9-in-1 USB-C dock | **LAN adapter** of the gateway, behind the monitor hub, passed to the VM | r8152, 1000 full, VM USB2 bus |
| Dell DA310u 7-in-1 | Spare. Removed from the gateway setup. Can give a Windows laptop an Ethernet port if it has none | Not passed to the VM |
| Airtel Fiber ZTE ZXHN F670L | **WAN-1.** 40 Mbps plan, 4 LAN ports, LAN 192.168.1.0/24, router 192.168.1.1, DHCP and IPv6 SLAAC (prefix 2401:4900:xxxx:xxxx::/64) | Upload rate **UNMEASURED**. Admin access UNVERIFIED |
| TP-Link TD-W8968 v3 (ADSL2+ modem router) | **LAN-side switch and 2.4 GHz access point**, DHCP off, ADSL/WAN port unused | 4 x 100 Mbps LAN ports, 802.11n 300 Mbps. Admin password and reset state **UNVERIFIED** |
| Samsung Galaxy M35 (Airtel SIM) | Wi-Fi client of the TP-Link AP. Optional **WAN-2** by USB tethering | 2 GB per SIM per test day (D17) |
| iPhone 11 | Wi-Fi client (video role) | |
| Samsung M36 | Wi-Fi client, or second phone | |
| Realme 7 | Wi-Fi client, or far 2.4 GHz slow station for PARTIAL S4 | |
| Neighbour's Jio JCOW407-IN | Mac management internet by Wi-Fi only if the monitor LAN is not used. **Never in the test path** | ISP-locked |
| iBall Baton, Beetel 450TC1 (old ADSL routers) | Possible extra switches only. Not planned | |
| Cables | 4 x Cat5, 1 x Cat6, 1 x Cat5e/6 | |

**Not used, with reasons.**
- Samsung Watch 4 Classic LTE: no useful role.
- Desktop PC (the original gateway), ESP32-S3 (the original slow Wi-Fi station), Uma's Jio fibre (the original WAN-1): not available.
- Any borrowed OpenWrt/mt76 AP: not available, so no FULL S4.

---

## 4. Hardware check results (VERIFIED 13 Dec 2026, 01:48 to 02:38 IST, by the VM agent)

| Check | Result |
|---|---|
| USB passthrough in UTM on the M5 | PASS |
| WAN adapter: Belkin INC001 on a Mac USB-C port, VM interface `enxa0cec8xxxxxx` (full name in the local config), r8152 driver (rtl8153a-4), 1000 Mbps full duplex, VM USB3 bus, cabled to Airtel LAN1 | PASS |
| LAN adapter: Honeywell HC000026 behind the monitor hub, VM interface `enx00e04cxxxxxx`, r8152 (rtl8153b-2), 1000 full, VM USB2 bus (480 Mbps, ample for a 40 Mbps line). It was cabled to Airtel LAN2 **for the check only** | PASS |
| Belkin replug | Same interface name, MAC and USB port | PASS |
| VM never paused: uptime matched wall clock over 2957 s; GNOME idle-delay 0, screen lock off, no suspend; Mac runs `caffeinate -dimsu` | PASS |
| No testbed conflict: only the system iperf3 service (PID 8696) runs; `ip netns list` is empty | PASS |
| VM management interface `enp0s1` (UTM shared network 192.168.64.x, default route metric 100), reachable from the Mac at 192.168.64.6 | PASS |

**Known issues found.**
1. NetworkManager auto-configures both USB NICs: DHCP leases 192.168.1.16 and 192.168.1.10, SLAAC addresses, and extra default routes with metric 106 and 107 plus IPv6 RA defaults. Both NICs must be made unmanaged or configured explicitly for the gateway role.
2. A Microchip 0424:284c Hub Feature Controller (part of the monitor hub, not a NIC) stays attached to the VM. A VM restart may be needed to detach it.
3. UTM quirks: several adapters show the same name "USB 10/100/1000 LAN"; the bus:address changes on replug; two devices with the same (0:1) address could not both be attached; the Dell DA310 was removed from the setup; the monitor's own LAN (0:4) must never be attached to the VM.
4. The VM's default route today is `enp0s1` (metric 100). Forwarded client traffic would leave through it, not through the Belkin, unless it is removed or demoted (section 6, item B2). **This is a derived risk, not yet observed.**

---

## 5. Topology

```
 Internet
    |
 Airtel ZTE F670L  (192.168.1.1, DHCP, NAT)
    | LAN1                                      LAN4
    |                                             |
 Belkin INC001 (USB-C, Mac port)         Dell monitor RJ45  ---> Mac management internet
    |  (passed to the VM)                 (Mac's own link, NOT in the test path)
 +--+----------------------------------------------------------+
 |  MacBook Air M5                                             |
 |   UTM Ubuntu VM = LagLens gateway (forwarding, NAT, CAKE)   |
 |     $WAN_IF  enxa0cec8xxxxxx   DHCP from Airtel (192.168.1.x)|
 |     $LAN_IF  enx00e04cxxxxxx   192.168.77.1/24 (static)     |
 |     enp0s1   192.168.64.x (UTM shared net, SSH from the Mac) |
 +--+----------------------------------------------------------+
    |
 Honeywell dock (behind the monitor hub, passed to the VM)
    | Cat cable
 TP-Link TD-W8968 v3  LAN port 1  (LAN IP 192.168.77.2, DHCP OFF, ADSL port unused)
    | LAN2 ---- Galaxy Book5 360  (wired, Dell DA310u if no RJ45)
    | LAN3 ---- Vivobook 16X      (wired)
    | LAN4 ---- spare
    +-- 2.4 GHz Wi-Fi AP ---- phones (M35, iPhone 11, M36, Realme 7)
```

**Rules.**
- The Honeywell must **never** be cabled to the Airtel router during gateway tests, and no client may connect to the Airtel router (cable or Wi-Fi). Otherwise clients bypass LagLens.
- The TP-Link has DHCP off. Its WAN/ADSL port stays empty. It is cabled by one of its LAN ports to the Honeywell. Before the test day cutover its LAN IP is changed from the factory default (commonly 192.168.1.1, which would clash with Airtel) to 192.168.77.2 (**UNVERIFIED**: admin access).
- The lab netns testbed and the real gateway never run at the same time in the VM.
- The Mac's own internet (git, updates, Claude) goes through the monitor LAN to Airtel LAN4 or through Wi-Fi. This shares the Airtel line with the test, so pause Mac cloud sync and updates during runs.

**Address plan.**

| Network | Subnet | Notes |
|---|---|---|
| Airtel LAN (WAN side of the gateway) | 192.168.1.0/24, router 192.168.1.1 | Gateway gets a DHCP lease on `$WAN_IF`. Double NAT (gateway then Airtel), accepted |
| LagLens LAN | **192.168.77.0/24** | Chosen to avoid 192.168.1.0/24 (Airtel), 192.168.64.0/24 (UTM) and 192.168.29.0/24 (common Jio default, and the old script default) |
| Gateway LAN address | 192.168.77.1/24 on `$LAN_IF` | Static. Router and DNS for clients |
| TP-Link management | 192.168.77.2 | Static |
| Clients | 192.168.77.100 to .200 | dnsmasq DHCP on `$LAN_IF` only, 12 h lease, router and DNS = 192.168.77.1. Reserve fixed addresses per device in `configs/home_pc.local.json` |
| IPv6 | **None on the LAN side** (decision in section 6, item B3) | No router advertisements from the gateway, so clients are IPv4-only |
| Dashboard | `127.0.0.1:8080` on the VM, reached from the Mac by an SSH tunnel to 192.168.64.6 | LAN access (D13) needs a token and a LAN-IP bind. Not planned |

---

## 6. Original pre-run build plan

This section is retained as the pre-run plan. Its present-tense readiness statements describe the state before the corrected rerun, not the current result. All items came from reading the repo as of HEAD f733301. File paths are relative to `laglens-build/`.

**B1. Internet-side iperf3 and ping server (blocking decision).**
`scenarios/runner.py` (`HomeExecutor`) and `clients/role_*.sh|.ps1` use one `--server` address for both the iperf3 target and the ping probe. If the server is the gateway's own LAN IP, traffic never crosses the Airtel line and nothing shows bufferbloat. A server on the Airtel LAN (for example the Mac) crosses the Belkin link at 1000 Mbps, so the 40 Mbps line is not the bottleneck either. A real test needs a server **beyond** the Airtel line. Options: (a) a public iperf3 server (availability and load **UNVERIFIED**, other users, rate limits), (b) a small cloud VM with a fixed IP (cost and account **UNVERIFIED**), (c) a friend's server. The probe and the load can share one host. Without B1 there is no REAL HOME test.

**B2. Gateway network profile (new work; existing scripts do not cover it).**
`deploy/pc_gateway_setup.sh` only sets the LAN address, sysctls (`ip_forward`, `ipv6.conf.all.forwarding`, `nf_conntrack_acct`), NAT masquerade on `$WAN_IF` (nft table `ip laglens_nat`), a dashboard drop rule (`inet laglens_ui`) and dnsmasq on `$LAN_IF`. It does **not**:
- set NetworkManager to leave both USB NICs alone (known issue 1). Needed: mark `$WAN_IF` and `$LAN_IF` unmanaged, or give them explicit profiles (for example `nmcli device set <if> managed no`, or a netplan file with the networkd renderer). Persistence across a VM reboot is a choice to make;
- configure the WAN: DHCP on `$WAN_IF` with a route metric lower than `enp0s1`'s, **or** remove `enp0s1`'s default route (keep its connected 192.168.64.0/24 route so SSH from the Mac keeps working);
- check that forwarded client traffic leaves through `$WAN_IF` (`ip route get 1.1.1.1 from 192.168.77.100 iif $LAN_IF` must say `dev $WAN_IF`).
Also the `down` mode keeps the LAN address and does not undo the sysctls until reboot (documented in the script header).

**B3. IPv6 decision.**
`pc_gateway_setup.sh` sets `net.ipv6.conf.all.forwarding=1`. On Linux, enabling forwarding makes the kernel ignore router advertisements on interfaces unless `accept_ra=2`, so `$WAN_IF` may lose its IPv6 default route (**UNVERIFIED**). Proposed decision: the test is **IPv4 only**. Do not send RAs on the LAN, do not run DHCPv6 (dnsmasq config in the script has none). Clients must not have another route to the internet, so IPv6 cannot bypass the gateway. The nft ruleset in `laglens/net/commands.py` has IPv6 twins, and the IPv6 case (`scenarios/S1v6.json`) is lab-only (EMULATED). State "IPv6 not tested on the real line" in the report.

**B4. Local config file (new, git-ignored).**
Copy `configs/home_pc.json` to `configs/home_pc.local.json` (git-ignored by `.gitignore`: `configs/*.local.json`) and set:
- `lan_iface` = `$LAN_IF`, `lan_cidr4` = `192.168.77.0/24`, `lan_cidr6` = `""`;
- `wans[0].iface` = `$WAN_IF`, **`wans[0].ifb` set explicitly** (for example `ifb-wan0`). The default would be `ifb-` + the interface name, which is 19 characters, and `laglens/core/validate.py` and `deploy/reset.sh` accept at most 15;
- `wans[0].down_kbit` and `up_kbit` = the measured Airtel rates from section 8 step 2 (the template has 40000/10000 placeholders; the emulated tests used 100/20 Mbps); `shape_frac` 0.9; `probe_target` = the B1 server or `1.1.1.1` (**UNVERIFIED** which is better); `gateway` = `192.168.1.1` (how the field is used: UNVERIFIED); `masquerade` is a config field only (the NAT comes from `pc_gateway_setup.sh`);
- `devices` with the real client addresses (names synthetic, for example `call-laptop`, `download-laptop`);
- `dashboard.host` stays `127.0.0.1`.

**B5. `deploy/vm_gate.sh` adaptation (environment, not code).**
Run it as `LAN_IF=$LAN_IF WAN_IF=$WAN_IF CLIENT_NET=192.168.77. GATE_OUT=results/<date>/vm_gate.txt`. The default `CLIENT_NET` is `192.168.29.`. Known limits of the script:
- G5 passes when conntrack shows a flow from the client net, even if that flow leaves through `enp0s1`. The route check in B2 is therefore an added manual check (called G5b below);
- G6 measures the Sent counter of the root CAKE on `$WAN_IF`, which is the **upload** direction. The client must run an **upload** (`iperf3 -c <server>` without `-R`). A download test would show no counter rise;
- G7 calls `deploy/reset.sh` with the default config path `configs/home_pc.local.json`. That file must exist (B4), or set `WANS="$WAN_IF"`;
- G4 turns GRO, GSO and TSO off on both NICs and does not turn them back on. No other script sets them. Decide whether the measured arms run with offloads off (proposal: yes, all arms the same, recorded in the manifest notes).
- `runner.py` accepts a REAL HOME run only if the last block of `results/<date>/vm_gate.txt` contains `gate: PASS`.

**B6. DNS for clients.**
dnsmasq hands out the gateway as DNS. The upstream resolver source on Ubuntu 24.04 (systemd-resolved stub at 127.0.0.53) is **UNVERIFIED**. Check from a client: `nslookup example.com 192.168.77.1`.

**B7. HomeExecutor gaps.** In `scenarios/runner.py`:
- `HomeExecutor` implements only `reset`, `set_arm`, `idle_probe`, `probe`, `start_load`, `inject` and `stop`. `collect` and `summarize` do nothing. A real-home S1 run therefore produces `manifest.txt` and `events.jsonl` but **no `summary.json`**. `tc -s qdisc` output must be saved by hand.
- `lab/summarize.py` writes the label `EMULATED (netns)` into `summary.json`. The runner only overwrites it through `_set_label` if `summary.json` already exists when the `summarize` step ends, which it does not in the home path. **Running `lab/summarize.py` by hand on a real-home folder would produce a file labelled EMULATED.** Needed: a home summarize step (or a documented manual command plus label fix) before any real number is reported.
- `idle_probe` and `probe` are operator-driven: the runner prints the client command, and a person copies `call_rtt.txt` into the run folder. Windows `role_call.ps1` has 1 ms resolution (whole-millisecond RTTs).
- `scenarios/S2.json` and `scenarios/S3.json` have `"envs": ["lab"]` only, so the runner refuses them with `--env home`. S2-style and S3-lite on real hardware are manual procedures unless these are extended.
- `scenarios/S1.json` is tagged `"wan": "fibre"`, so the runner refuses it on a SIM (`--sim`). A SIM variant needs `bitrate_mbps` on every `start_load` and `"wan": "any"` (new scenario file).
- `scenarios/S5.json` `move_bulk_wan2` is operator-driven in the home path, and policy routing for WAN-2 is **UNVERIFIED** (no real two-WAN run has ever been done).

**B8. Hub Feature Controller.** Detach the Microchip 0424:284c from the VM (UTM USB menu, or restart the VM) before the gate run. If it cannot be detached it is harmless to the test (not a NIC).

**B9. Time and clocks.** Windows clients and the VM have independent clocks. Added latency uses RTTs only, so this does not matter, but the manual copy of files needs per-run folder names (the runner never overwrites a run directory).

**B10. Reverse path.** After the test: `sudo deploy/reset.sh --all`, re-enable NetworkManager on both NICs or unplug them, restore the default route, and put the TP-Link and clients back. Test that the Mac and VM have normal internet.

---

## 7. Gates (G1 to G7, restated for this topology)

Real-home results count as **REAL HOME** only if all gates pass (`docs/04` section 1 label rules). If any gate fails: no real claims, anything measured is EMULATED or "observation only", the failure is written in `HANDOFF.md`, and section 9 applies.

Variables: `WAN_IF=<Belkin interface>`, `LAN_IF=<Honeywell interface>`, client example 192.168.77.100.

| Gate | Exact check | Pass criterion |
|---|---|---|
| G1 | `ip -br link show $LAN_IF; ip -br link show $WAN_IF`, both with LOWER_UP, and `ethtool $WAN_IF` / `ethtool $LAN_IF` | Both present, 1000 Mbps full duplex, link detected |
| G2 | `ip -4 -br addr show dev $WAN_IF` shows a 192.168.1.x lease, and `curl -s --interface $WAN_IF https://1.1.1.1` works | Address present, curl returns |
| G3 | `sysctl net.ipv4.ip_forward net.ipv6.conf.all.forwarding` | Both 1 |
| G4 | `tc qdisc replace dev $LAN_IF root cake bandwidth 20mbit`; IFB ingress redirect on `$WAN_IF`; `tc -s qdisc show`; `ethtool -K <nic> gro off gso off tso off` on both NICs | No errors, cake visible |
| G5 | A wired client (DHCP from the VM) runs `tracert 1.1.1.1` (Windows) or `traceroute` and hop 1 is 192.168.77.1; the VM's `conntrack -L` shows flows from 192.168.77.x | VM is hop 1, flows seen |
| G5b (added) | On the VM: `ip route get 1.1.1.1 from 192.168.77.100 iif $LAN_IF`; also a second client check that the public IP seen by `curl https://ifconfig.me` is the Airtel line's, and that `$WAN_IF` byte counters rise while it runs | Route says `dev $WAN_IF`, WAN counters rise, `enp0s1` counters do not |
| G6 | CAKE at 5 Mbit on `$WAN_IF` root; the client runs an **upload** iperf3 to the B1 server for the 20 s window | Measured rate between 0.5 and 5.5 Mbit/s and `tc -s` Sent counter rises |
| G7 | `deploy/reset.sh` (with `WANS="$WAN_IF"` or the local config) | No `inet laglens` table, no cake on `$WAN_IF`, `curl --interface $WAN_IF` still works, a client still has internet |
| X1 (added, informational) | Idle RTT to the B1 server from a wired client through the gateway, 60 s, versus the same measurement from the Mac directly over its own link | Difference is recorded. Proposed stop if the gateway adds more than 5 ms median or more than 20 ms p99 at idle (the USB passthrough and VM path may add jitter). The numbers are proposals, not measured |

---

## 8. Test procedure

All times are estimates. Roles use the scripts in `clients/` (`role_call`, `role_download`, `role_game`, `role_video`, each as `.ps1` for Windows and `.sh` for Mac/Linux). They only generate traffic and write files, and never change network settings.

**Step 0. Preparation (before cabling).**
- Mac: `caffeinate -dimsu`; close sync apps; free disk; pull the repo in the VM.
- VM: B2, B4 done. Install and check: `iperf3`, `irtt` (optional), `conntrack`, `dnsmasq`, `jq`, `tcpdump`. `sudo modprobe sch_cake ifb act_mirred act_ctinfo nf_conntrack` prints no error.
- Windows laptops: iperf3 in `C:\tools\iperf3`, `clients\` copied, `Set-ExecutionPolicy -Scope Process Bypass`. Check Ethernet presence (open question 2). Forget the Airtel Wi-Fi network on every client and turn off other adapters.
- Change the TP-Link LAN IP to 192.168.77.2, DHCP off (open question 3).

**Step 1. Cabling and gate.** Cable per section 5. Start dnsmasq/NAT via `deploy/pc_gateway_setup.sh up` with `LAN_IF`, `WAN_IF`, `LAN_ADDR=192.168.77.1/24`, `DHCP_START=192.168.77.100`, `DHCP_END=192.168.77.200`. Check each client gets an address (`ip neigh`). Run G1 to G7, G5b and X1. Write `results/<date>/vm_gate.txt` through `GATE_OUT`. **No gate PASS means no REAL HOME runs.**

**Step 2. Line-rate measurement.** One wired client, arm `none`, through the gateway to the B1 server:
- download: `iperf3 -c <server> -R -P 4 -t 20`, 5 runs, at least 30 s apart;
- upload: `iperf3 -c <server> -P 4 -t 20`, 5 runs;
- idle RTT: 60 s probe before each series.
Take the **median** as the line rate. Write it into `configs/home_pc.local.json` (`down_kbit`, `up_kbit`). Record the min and max too. Stop rule in section 9 if the rate is unstable.

**Step 3. Smoke.** Each role script runs 10 s from its client. The dashboard opens through the SSH tunnel. The decision log `results/live/decisions.jsonl` grows. Start `data_usage.csv` bookkeeping for any SIM used.

**Step 4. S1 on the Airtel line (core test).**
- Scenario `scenarios/S1.json`: idle probe 10 s, then `iperf3 -R -P 4` download for 30 s with the call probe running 28 s. About 150 MB per run at 40 Mbps (4 streams, 30 s).
- Clients: **call probe** (`role_call`) on the Galaxy Book (wired); **download** (`role_download`) on the Vivobook (wired). The call and the download run on **different** clients, as in the lab.
- Arms and order (interleaved to spread drift): `none`, `static`, `laglens`, repeated. **N = 3 per arm** (9 runs), N = 5 if time allows. Optional `none-AA` once.
- Runner: `python3 -m scenarios.runner scenarios/S1.json --env home --arm <arm> --run <k> --seed <k> --server <B1 server> --config configs/home_pc.local.json`. It refuses without the gate file. For `static` the runner prints the exact CAKE commands to paste as root and the undo commands. The `laglens` arm starts the daemon.
- Between runs: wait 30 s, `deploy/reset.sh`, confirm `tc qdisc show dev $WAN_IF` shows no cake before `none` runs (default qdisc recorded).
- Per run, by hand (see B7): copy `call_rtt.txt` to `idle_rtt.txt` and `load_rtt.txt`, copy `download.json`, save `tc -s qdisc show dev $WAN_IF` and `dev <ifb>`, and for the `laglens` arm the decision log.
- Metrics, definitions in `docs/04` section 6: added latency p50/p95/p99 (loaded RTT percentile minus median idle RTT of the same run), jitter, loss, goodput (`iperf3 end.sum_received`). Targets from `docs/04` section 8: LagLens added p95 under 30 ms, goodput at least 90 percent of `none`. These are targets, not claims.
- Data: the Airtel fixed line has no per-day cap known to us (**UNVERIFIED**, a fair-usage limit may exist). 9 runs cost about 1.4 GB, 15 runs about 2.3 GB, plus the line-rate measurement (about 0.5 GB).

**Step 5. S3-lite (only if S1 is complete and time remains).** Manual, 3 clients at once for 60 s per arm, N = 2 per arm, arms `none`, `static`, `laglens`:
- Galaxy Book (wired): `role_game` (UDP 60 pps, 100 B, both ways) and the call probe;
- Vivobook (wired): `role_download` with `RATE=` unset (full rate);
- iPhone or M36 (TP-Link Wi-Fi): `role_video` equivalent (4 MB chunk every 4 s; no phone script, use a laptop on Wi-Fi if needed).
The runner does not support S3 on `--env home` (B7), so the operator starts the roles on cue and saves the files by hand. Report game added latency p95 and per-client goodput. Jain's index only if there are at least 3 comparable clients; a single download plus game gives no meaningful Jain value. This is a **lite** version of S3 and is labelled so.

**Step 6. S2-style line dip: NOT PLANNED as a real test.** The Airtel line cannot be dipped on command. A rate step injected by `tc` on the gateway would be an injected condition on a real path, and it would need new code (the root qdisc slot is already CAKE). A phone WAN (Galaxy M35 tether) varies on its own but gives no ground truth. Proposal: skip, and keep S2 as EMULATED only. The reviewer may change this (question 4).

**Step 7. S5 (only if WAN-2 is verified; otherwise skipped).** Galaxy M35 USB tethering passed to the VM as a second WAN with its own CAKE and IFB, policy routing for WAN-2 (table 200, fwmark 0x200). Needs: a second `wans[]` entry, G1 to G6 for the second WAN, a data budget of at most 1600 MB planned per SIM, and a SIM scenario variant with `bitrate_mbps` (B7). No real two-WAN run has ever been done. Likelihood of finishing in time: low. Cut first.

**Step 8. PARTIAL S4 (optional).** A far 2.4 GHz phone (Realme 7 or M36) at the edge of the TP-Link range acts as the slow station while the Galaxy Book on cable runs call probe plus download. LagLens can only **locate and advise** (Wi-Fi station verdict), never apply airtime weights. Caveat: the TP-Link is a separate device and LagLens has no view of its station table (`iw` stats need a Wi-Fi interface under LagLens control), so the Wi-Fi verdict would rest on latency split alone (**UNVERIFIED**). Probably not achievable without more work. Label as PARTIAL or skip.

**Step 9. Recording and capture points.**
- Mac screen at 1080p: dashboard full screen during a `laglens` run, and the Lag Report text.
- Phone video: wide shot of the cabling and the gateway.
- Call-freeze clip: a video call on the Galaxy Book (wired) with the Vivobook download, `none` arm versus `laglens` arm.
- Boost demo: boost the call device from the dashboard, countdown, Lag Report line.
- Clip names `S1_none_run1.mp4` and so on; raw clips stay out of git (`video/raw/` is ignored).

**Step 10. Storage and labelling.**
- Run folders: `results/<date>/real_home/<scenario>/<arm>/run<k>/` (created by the runner: `manifest.txt`, `events.jsonl`, plus hand-copied files). Gate file `results/<date>/vm_gate.txt`. SIM usage `results/<date>/data_usage.csv` (columns `time, sim, run_id, run_mb, cumulative_mb`).
- Exact result label for the corrected rerun: **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)**.
- REAL HOME and EMULATED results go in separate tables and charts, never in one row.
- Commit anonymised results only (D16): no real MACs, no Airtel public IP or IPv6 prefix, synthetic device names. Real identifiers stay in `configs/home_pc.local.json`.
- Update `HANDOFF.md` with the gate outcome, the measured line rates and the data totals.

**Step 11. Teardown.** `sudo deploy/reset.sh --all`, restore NetworkManager and default route, recable the Honeywell away from the gateway role, restore the TP-Link, and confirm normal internet on the Mac and VM.

---

## 9. Pass/fail and stop rules

**Result is REAL HOME only if:** all of G1 to G7, G5b pass and X1 is recorded; `vm_gate.txt` ends with `gate: PASS`; the B7 label problem is solved (no real run reported with a `summary.json` labelled EMULATED).

**Stop and fall back to EMULATED-only submission when any of these happens:**
1. Any gate fails twice after a fix attempt, or the gate is not passing by the **cut-off time** in section 10.
2. No internet-side server (B1) is available.
3. Line rate unstable: in the 5-run measurement the minimum is below 70 percent of the median in either direction (proposed threshold). Then use the median only for a labelled **observation**, or stop.
4. The `none` arm shows **no problem to solve**: added latency p95 under 50 ms (proposed threshold) means the Airtel line has little bufferbloat under this load. Then report honestly that no real improvement could be shown on this line, and do not claim one.
5. The Honeywell or Belkin drops during a run, or the VM pauses: discard that run, keep it as `run<k>.failed-HHMMSS`, retry once. A second drop on the same adapter ends the real test.
6. A client is found to have another route to the internet (Airtel Wi-Fi, IPv6, a second adapter): discard all runs since the last check.
7. Total real-home effort passes the hard stop time in section 10, whatever the progress.

**Reporting rules.** A run where LagLens does not beat static or `none` is still reported. The emulated finding "LagLens equals static CAKE in S1" is expected to hold in the real S1 too. Results that do not favour LagLens go into a "results that do not favour us" section.

**Success targets (from `docs/04` section 8, targets only):** LagLens added p95 under 30 ms, goodput at least 90 percent of `none`, no starvation, CPU under 5 percent of one core (CPU under UTM is not comparable to the old i7-8700 figure and is reported with that caveat).

---

## 10. Timeline (estimates only)

Now is about 02:40 IST Sunday 13 Dec 2026. Internal submission target 18:00 IST (official deadline UNVERIFIED, possibly 23:59 IST).

| When (est.) | Duration | Step | Who |
|---|---|---|---|
| After approval | 1.5 to 2 h | Section 6 build work (B2 to B6, B8). B7 only as notes unless time allows | Uma (with a coding agent) |
| Then | 30 min | TP-Link setup, client install, cabling (Step 0 and 1) | Uma, Kesav |
| Then | 45 min | Gates G1 to G7, G5b, X1 | Uma |
| Then | 30 min | Line-rate measurement (Step 2), smoke (Step 3) | Uma, Kesav |
| Then | 60 to 90 min | S1 N=3 (9 runs, about 5 to 8 min each with manual file handling) | Uma runs; Kesav starts and stops client roles |
| Optional | 45 min | S3-lite, recordings (Steps 5, 9) | both |
| Then | 30 min | Teardown, copy and anonymise results, `HANDOFF.md` | Uma |
| **Hard stop for real-home work** | **about 14:00 IST** | Leaves about 4 h for deck, video and checks before an 18:00 internal target | decision by Uma |
| Cut-off for the gates | about 09:00 IST | If gates are not passing by then, take the fallback (section 9, rule 1) | Uma |

Who is available at what time (Kesav on Sunday, who owns the Airtel router) is **UNVERIFIED**. Clients that need a person: Kesav starts and stops the roles on cue; Uma runs the gateway, the runner and recordings.

---

## 11. Risks and mitigations

| # | Risk | Mitigation |
|---|---|---|
| 1 | USB adapter drops or renumbers (UTM changes bus:address on replug; r8152 resets) | Pass through by vendor/product and keep cables fixed. Do not touch the adapters during runs. Check `ip -br link` before each run; discard a run with a link flap |
| 2 | UTM USB quirks (same names for several adapters, two (0:1) devices, Hub Feature Controller) | Attach one adapter at a time and record the interface names. Never attach the monitor's own LAN. Restart the VM to detach the hub controller |
| 3 | Mac or VM sleeps or throttles | `caffeinate -dimsu`, power adapter connected, check uptime against wall clock after the run (as in the 2957 s check) |
| 4 | VM adds jitter or latency (USB passthrough, QEMU scheduling) | X1 measurement at idle, same path for all arms, say so in the report |
| 5 | VM keeps its `enp0s1` default route, so client traffic leaves outside the test path | Section 6 item B2 and gate G5b |
| 6 | NetworkManager reconfigures the NICs during the run | Unmanaged NICs (B2), re-check addresses before each run |
| 7 | Wi-Fi is the bottleneck: TP-Link 2.4 GHz 802.11n shares airtime between phones | Wired clients for S1 (call plus download). Wi-Fi phones only in S3-lite and idle. Report as a limitation |
| 8 | TP-Link 100 Mbps LAN ports | Above the 40 Mbps line, so not the bottleneck for the Airtel line; **UNVERIFIED** for the 90 percent cap case (about 36 Mbps) |
| 9 | Airtel router behaviour: its own buffering, QoS, ALG, DHCP lease changes, fair-usage policy, background load from other users | Measure `none` first and repeat; keep the Mac's other traffic off; record time of day. Results are valid for this line at this time only |
| 10 | Double NAT (gateway then Airtel) | CAKE `nat` keyword is already in the commands (`laglens/net/commands.py`). Inbound services are not tested |
| 11 | IPv6 bypass (clients with another IPv6 path, or Airtel RA reaching clients) | LAN has no RAs; clients forget the Airtel Wi-Fi; G5b public-IP check; IPv4-only statement |
| 12 | Internet-side server unreliable or rate limited (public iperf3) | Use a server we control if possible (B1); repeat runs; record server and time |
| 13 | Probe resolution and noise: Windows ping has 1 ms resolution; internet jitter masks small differences | N=3 or more, same idle probe per run, interleaved arms, medians with min and max |
| 14 | Mobile data: SIM 2 GB per day (D17), runner stops a planned run above 1600 MB | No SIM use except an optional short S5; Airtel fixed line carries the heavy runs |
| 15 | Operator errors in the manual steps (wrong file copied, wrong label) | One run folder per run, never overwritten; checklist; the B7 label problem fixed before reporting |
| 16 | Time: the real test displaces deck and video work | Hard stop 14:00 IST and the fallback in section 9 |
| 17 | Cabling mistake puts the Honeywell on the Airtel router, so clients bypass LagLens | Label the cables; G5 and G5b catch it |

---

## 12. Open questions and decisions

**For the reviewer (Claude):**
1. Topology approval (section 5), including double NAT and the use of the TP-Link as a switch and AP.
2. Which option for the internet-side server (B1)?
3. Are the proposed numeric thresholds acceptable: X1 (5 ms median, 20 ms p99 idle penalty), line stability (min at least 70 percent of median), baseline problem (`none` added p95 at least 50 ms)?
4. Is N=3 per arm enough for a real-home claim, given real-internet noise, or should the plan be N=5 with fewer scenarios?
5. Is it acceptable to label the result "REAL HOME" when the gateway is a UTM VM (as `docs/01` section 1 already allows) and IPv6 is not tested?
6. Priority order if time runs short (proposal: S1 first, S3-lite second, recordings, then PARTIAL S4, S5 last).

**For the user (Uma and Kesav):**
1. Submission deadline: confirm on the portal (23:59 IST Sun 13 Dec, or earlier).
2. Do the Galaxy Book5 360 and the Vivobook 16X have built-in Ethernet? If not, the Dell DA310u can serve one of them; a second adapter is needed for the other.
3. TP-Link TD-W8968 v3: is the admin password known, or can it be factory reset? Can its LAN IP and DHCP be changed from a wired client?
4. Airtel F670L: is admin access available (to read the line status and check IPv6, optional)? Is there a fair-usage data limit on the plan?
5. Who owns and is present with the Airtel router on Sunday, and when is Kesav available?
6. WAN-2 by Galaxy M35 tethering (S5): yes or no? Default in this plan is no.
7. PARTIAL S4 with a far phone: yes or no? Default is skip.
8. Is a cloud VM (or another server beyond the Airtel line) available for iperf3 and ping (B1)?
9. May a coding agent be given time for the build work in section 6 (about 2 hours), at the cost of deck and video time?
