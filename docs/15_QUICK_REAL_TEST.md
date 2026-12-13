# 15. Quick real test (2026-12-13)

One WAN (Airtel), one laptop, arms `none` and `laglens`, N=2. Run the commands one line at a time in the Ubuntu VM unless a step says otherwise. Items marked **UNVERIFIED** have not been run on this setup.

**Hard NO-GO at 20:10 IST.** If any check below fails by then, run section 7 (undo) and stop.

## Facts

| Item | Value |
|---|---|
| WAN_IF | `enxa0cec8fddf40` (Belkin, Airtel) |
| LAN_IF | `enx00e04c661dc2` (Honeywell, Dell DA310u, Galaxy Book) |
| LAN | `192.168.77.0/24`, gateway `192.168.77.1` |
| VM management | `enp0s1`, `192.168.64.6` |
| Config | `configs/home_pc.local.json` (git-ignored; one WAN `airtel`, ifb `ifb-wan0`, 40000/10000 kbit, probe `1.1.1.1`, `lan_cidr6` empty) |
| Dashboard | `127.0.0.1:8080`, loopback only, no token needed. For a non-loopback bind set `LAGLENS_TOKEN` in the environment; never write it in a file |

## 1. Shell variables and output folder

```
WAN_IF=enxa0cec8fddf40
LAN_IF=enx00e04c661dc2
R=results/20261213/real_home_quick; mkdir -p $R
```

## 2. dnsmasq (UNVERIFIED: is it installed?)

```
which dnsmasq || sudo apt install -y dnsmasq
```

The install needs internet through `enp0s1`. dnsmasq may conflict with systemd-resolved on port 53. The setup script sets `bind-interfaces`, which should avoid it (UNVERIFIED). If dnsmasq fails to start, check `systemctl status dnsmasq`.

## 3. Network prep, in order

```
nmcli dev set $LAN_IF managed no
C="$(nmcli -g GENERAL.CONNECTION dev show $WAN_IF)"
sudo nmcli con mod "$C" ipv4.route-metric 50 ipv6.method disabled
sudo nmcli dev reapply $WAN_IF
ip route | grep default
```

The last line must list the default route via `enxa0cec8fddf40` with `metric 50` first. If not, stop.

## 4. Gateway up

```
export LAN_IF WAN_IF LAN_ADDR=192.168.77.1/24 DHCP_START=192.168.77.100 DHCP_END=192.168.77.200
sudo -E deploy/pc_gateway_setup.sh up
```

Connect the laptop to the LAN adapter. It should get an address in `192.168.77.100-200`.

## 5. Checks (saved to `checks.txt`)

```
ip route | tee $R/checks.txt
ip route get 1.1.1.1 from 192.168.77.100 iif $LAN_IF | tee -a $R/checks.txt
```

Laptop (PowerShell). Paste both outputs into `checks.txt`; the tracert first hop must be `192.168.77.1`:

```
ipconfig
tracert -d -h 3 1.1.1.1
```

After LagLens runs (during the `laglens` arm), save the ifb counters, which must show packets on `ifb-wan0`:

```
sudo tc -s qdisc show dev ifb-wan0 | tee -a $R/checks.txt
```

## 6. Run

Dry run first, then the real run. The orchestrator takes env vars (**UNVERIFIED: matches the interface of `lab/real_quick_orchestrator.sh` written by Agent 1; check its header and adjust if it uses flags**):

```
sudo lab/real_quick_orchestrator.sh --dry-run
sudo WAN_IF=$WAN_IF LAN_IF=$LAN_IF CONFIG=configs/home_pc.local.json ARMS="none laglens" N=2 lab/real_quick_orchestrator.sh
```

On the laptop, press Enter in step with the VM operator:

```
powershell -ExecutionPolicy Bypass -File clients\quick_run.ps1
```

Dashboard on the Mac (run on the Mac, then open `http://127.0.0.1:8080`):

```
ssh -L 8080:127.0.0.1:8080 uma@192.168.64.6
```

Summarise (UNVERIFIED: `analysis/summarize_real_quick.py` is written by another agent):

```
python3 analysis/summarize_real_quick.py $R
```

## 7. Undo

```
sudo deploy/pc_gateway_setup.sh down
nmcli dev set $LAN_IF managed yes
sudo nmcli con mod "$C" ipv4.route-metric -1 ipv6.method auto
sudo nmcli dev reapply $WAN_IF
```

If `$C` is empty in a new shell, run `C="$(nmcli -g GENERAL.CONNECTION dev show $WAN_IF)"` first. If LagLens state remains, `sudo python3 -m laglens --reset` (see `deploy/reset.sh`).

## Outcome 13 Dec

Result: the test ran end to end but is INCONCLUSIVE. Gateway came up on the VM (LAN 192.168.77.1/24 on the Honeywell adapter, WAN via the Belkin to Airtel). dnsmasq DHCP failed (port 53 conflict), so the Galaxy Book used static 192.168.77.100/24, gateway .1, DNS 1.1.1.1. tracert hop 1 was 192.168.77.1, ping 1.1.1.1 got 4/4, `ip route get` confirmed the WAN adapter. Orchestrator ARMS="none laglens", N=2, 4 runs, daemon torn down cleanly; `summarize_real_quick` ran. The load capture failed: goodput 0.0 Mbps in every run in both arms (added p95 about 2.1 ms laglens vs 2.0 ms none), so the laptop's curl load almost certainly did not run. Not a performance result, not a bufferbloat finding; no REAL HOME number is used anywhere. Open issues: (1) dnsmasq port 53 conflict; (2) client load not generated; (3) dashboard Boost button showed no confirmation, probably no access token saved, unconfirmed whether a bug; no boost footage from the real take.

Next fix ideas (UNTESTED):

- Verify the curl load on the laptop with progress visible (`curl -o NUL --progress-bar`, or watch Task Manager), or measure laptop-side bytes (for example `netstat -e` before and after) so goodput does not depend only on the VM.
- DHCP: set `port=0` in the dnsmasq config (DHCP only, no DNS), or disable the systemd-resolved stub listener (`DNSStubListener=no`), then retry DHCP instead of a static IP.
- Boost: save the access token in the dashboard before pressing Boost, then check the response.
- Rerun N=2 only after these are checked; until then no real-home number is reported.

## Corrected rerun result template

**PENDING VERIFIED RERUN. These fields are not results.** Keep them unresolved unless both arms have nonzero WAN goodput and saved routing evidence proves client traffic traversed the gateway and intended WAN. Use `results/20261213/real_home_quick/summary.json` and `REPORT.md`, or a new dated rerun path supplied by Uma. The complete field list, ranges, validity rules and replacement gate are in `FINAL_RESULTS_PLACEHOLDERS.md`.

| Field | Pending value |
|---|---|
| Validity | `{{REAL_VALIDITY}}` |
| Exact label | `{{REAL_LABEL}}` |
| Date | `{{REAL_DATE}}` |
| N per arm | `{{REAL_N}}` |
| None idle median / load p95 | `{{REAL_NONE_IDLE_MED_MS}}` / `{{REAL_NONE_LOAD_P95_MS}}` ms |
| LagLens idle median / load p95 | `{{REAL_LAGLENS_IDLE_MED_MS}}` / `{{REAL_LAGLENS_LOAD_P95_MS}}` ms |
| None added p95 median [min to max] | `{{REAL_NONE_ADDED_P95_MED_MS}}` [`{{REAL_NONE_ADDED_P95_MIN_MS}}` to `{{REAL_NONE_ADDED_P95_MAX_MS}}`] ms |
| LagLens added p95 median [min to max] | `{{REAL_LAGLENS_ADDED_P95_MED_MS}}` [`{{REAL_LAGLENS_ADDED_P95_MIN_MS}}` to `{{REAL_LAGLENS_ADDED_P95_MAX_MS}}`] ms |
| None goodput median [min to max] | `{{REAL_NONE_GOODPUT_MED_MBPS}}` [`{{REAL_NONE_GOODPUT_MIN_MBPS}}` to `{{REAL_NONE_GOODPUT_MAX_MBPS}}`] Mbps |
| LagLens goodput median [min to max] | `{{REAL_LAGLENS_GOODPUT_MED_MBPS}}` [`{{REAL_LAGLENS_GOODPUT_MIN_MBPS}}` to `{{REAL_LAGLENS_GOODPUT_MAX_MBPS}}`] Mbps |
| Loss, none / LagLens | `{{REAL_NONE_LOSS_PCT}}` / `{{REAL_LAGLENS_LOSS_PCT}}` % |
| Gateway / gate | `{{REAL_GATEWAY_STATUS}}` / `{{REAL_GATE_STATUS}}` |
| Sources | `{{REAL_SUMMARY_PATH}}`; `{{REAL_REPORT_PATH}}` |

Before export, `git grep -n -E '\{\{REAL_' -- '*.md' '*.py'` must print nothing. Unresolved tokens block submission.
