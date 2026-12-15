# 15. Quick real test (2026-12-13)

One WAN (Airtel), one laptop, arms `none` and `laglens`, N=2. Run the commands one line at a time in the Ubuntu VM unless a step says otherwise. Items marked **UNVERIFIED** have not been run on this setup.

**Hard NO-GO at 20:10 IST.** If any check below fails by then, run section 7 (undo) and stop.

## Facts

| Item | Value |
|---|---|
| WAN_IF | Set from `configs/home_pc.local.json` (Belkin, Airtel); the real name is not committed |
| LAN_IF | Set from `configs/home_pc.local.json` (Honeywell, Galaxy Book); the real name is not committed |
| LAN | `192.168.77.0/24`, gateway `192.168.77.1` |
| VM management | `enp0s1`, address recorded only in the local config |
| Config | `configs/home_pc.local.json` (git-ignored; one WAN `airtel`, ifb `ifb-wan0`, 40000/10000 kbit, probe `1.1.1.1`, `lan_cidr6` empty) |
| Dashboard | `127.0.0.1:8080`, loopback only, no token needed. For a non-loopback bind set `LAGLENS_TOKEN` in the environment; never write it in a file |

## 1. Shell variables and output folder

```
WAN_IF="${WAN_IF:?set WAN_IF from configs/home_pc.local.json}"
LAN_IF="${LAN_IF:?set LAN_IF from configs/home_pc.local.json}"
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

The last line must list the default route via `$WAN_IF` with `metric 50` first. If not, stop.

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

Dry run first, then the real run. Both commands pass the required interfaces and local config explicitly. The orchestrator verifies that both interfaces exist before printing or collecting operations:

```
sudo WAN_IF="$WAN_IF" LAN_IF="$LAN_IF" CONFIG=configs/home_pc.local.json lab/real_quick_orchestrator.sh --dry-run
sudo WAN_IF="$WAN_IF" LAN_IF="$LAN_IF" CONFIG=configs/home_pc.local.json ARMS="none laglens" N=2 lab/real_quick_orchestrator.sh
```

On the laptop, press Enter in step with the VM operator:

```
powershell -ExecutionPolicy Bypass -File clients\quick_run.ps1
```

Dashboard on the Mac. First run this in the VM and note the local management address it prints:

```
ip -4 -o addr show dev enp0s1 scope global | awk '{split($4, a, "/"); print a[1]; exit}'
```

Then assign that address only in the Mac shell and open `http://127.0.0.1:8080`:

```
printf 'VM management IP: '; read -r VM_MGMT_IP; export VM_MGMT_IP
: "${VM_MGMT_IP:?VM management IP is required}"
ssh -L 8080:127.0.0.1:8080 uma@"$VM_MGMT_IP"
```

Summarise (**UNVERIFIED** for this setup):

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

### Corrected successful rerun

**REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).**

| Metric | none | LagLens |
|---|---:|---:|
| Idle RTT median | 20.8 ms | 20.8 ms |
| Load RTT p50 | 100-250 ms | 21-27 ms |
| Load RTT p95 | 220 ms | 27 ms |
| Load RTT p99 | 300 ms | 35 ms |
| Added latency p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

Approximate per-run added p95 and goodput:

- none run 1: about 180 ms and 38.0 Mbps
- none run 2: about 220 ms and 38.4 Mbps
- LagLens run 1: about 5 ms and 34.1 Mbps
- LagLens run 2: about 7 ms and 34.5 Mbps

The canonical supplied results are in `REAL_HOME_RESULTS.md`.

### Earlier failed quick attempt, superseded

Before the corrected rerun, a quick attempt brought up the gateway and routing but failed to generate or capture the client load. It recorded 0.0 Mbps goodput in every run in both arms. That attempt is not a performance result and is superseded by the corrected successful rerun above. Its setup details remain useful history: dnsmasq DHCP hit a port 53 conflict, the Galaxy Book used static 192.168.77.100/24, and the dashboard Boost press showed no confirmation.
