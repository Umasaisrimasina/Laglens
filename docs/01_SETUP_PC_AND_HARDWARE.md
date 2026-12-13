# 01 · Setup: the PC, tools, topologies, Wi-Fi, checks

This setup guide doubles as a brief deliverable: "prerequisites, exact versions, commands, configuration and verification steps". Record the **exact versions** you actually install in `HANDOFF.md` (output of the version commands in §3).

## 0. Devices

> **Update 12 Dec 2026 (hardware reality).** No desktop PC and no ESP32-S3 are available. The home line is **Kesav's Airtel router, 40 Mbps plan (upload not yet measured), 4 LAN ports**, not Uma's Jio fibre. The gateway candidate is now the **MacBook M5 running the existing UTM Ubuntu VM** (`uma-QEMU-Virtual-Machine`, QEMU backend) with USB-to-LAN adapters passed through to the VM. **Status: PROPOSED. USB passthrough on this M5 / macOS is UNVERIFIED** (a 15-minute check is pending). The PC rows and the PC-based §1 / §5 below are kept as the original plan and are **superseded** by §0b. Where this file says "PC", read "the Mac's UTM VM" once §0b is verified.

### 0a. Current device list (12 Dec 2026)

| Role | Device | Owner | Status |
|---|---|---|---|
| **LagLens gateway (proposed)** | MacBook M5 16 GB running the **UTM Ubuntu VM** (QEMU backend), USB-LAN adapters passed through | Uma | PROPOSED, passthrough UNVERIFIED |
| Network adapters | 3 x USB-C to LAN, 1 x USB-A to LAN, a USB hub | Uma | Owned, chipsets not yet recorded |
| Hub monitor | Dell P322QE 32-inch 4K USB-C hub (RJ45 LAN port, USB-A downstream ports): the Mac's own management connection, or extra ports | Uma | Owned |
| WAN-1 (real) | **Kesav's Airtel router**, 40 Mbps plan, upload rate not yet measured, 4 LAN ports | Kesav | Owned, **line rates to be measured** |
| WAN-2 (optional) | Samsung Galaxy M35 with an Airtel SIM, USB tethering (mobile data, 2 GB per SIM per test day, D17) | Uma/Kesav | Owned, optional |
| Neighbour's Jio Wi-Fi | Wi-Fi only: for the Mac's own internet/management, **not a test WAN** | Kesav | Not a test device |
| Clients | Galaxy Book5 360 (game), Vivobook 16X (download), both Windows 11 (Kesav); **Ethernet ports UNVERIFIED** | Kesav | Ethernet UNVERIFIED |
| Builder machine | The same MacBook M5 (Kiro, lab) | Uma | In use |
| **Not available** | Desktop PC (i7-8700), ESP32-S3, borrowed Wi-Fi AP / ALFA (unless verified later) | - | S4 NOT TESTED |

### 0b. Proposed Mac/UTM gateway topology (PROPOSED, UNVERIFIED)

```
Airtel router LAN port ──USB-LAN #1 (WAN, passed to the VM)──┐
                                                             ├──► UTM Ubuntu VM = LagLens gateway
wired test laptop(s) ◄──USB-LAN #2 (LAN, passed to the VM)───┘
Mac management: Wi-Fi (neighbour's Jio) or the Dell monitor's LAN port. Not in the test path.
```
- Preferred: USB passthrough of two adapters to the VM. Fallback: UTM **bridged** mode on a wired adapter (then client traffic crosses the VM only if the VM is the clients' gateway; prove it with G5).
- More clients: a third adapter bridged on the LAN side, or a switch. Clients must be wired (no Wi-Fi AP on the LagLens LAN side).
- Run `caffeinate -dimsu` on the Mac during tests (no sleep).
- The lab netns testbed and the real gateway **never run at the same time** in the VM.
- Line rates for real runs must be **re-measured on the 40 Mbps Airtel line**. Emulated results used 100/20 Mbps.
- The VM gate G1-G7 (§1) still decides REAL HOME vs EMULATED. If it fails, label results EMULATED.

### Original device table (superseded, kept for the record)

| Role | Device | Where |
|---|---|---|
| **LagLens gateway** | Desktop PC (Windows host): i7-8700 (6C/12T), 24 GB RAM, 512 GB NVMe, GT 1030 (not needed), running the **Ubuntu 24.04 VM** (D14) | Uma |
| Lab (EMULATED) | The same Ubuntu VM, network namespaces | Uma |
| WAN options | Jio router (fibre); Jio/Airtel phones on USB tethering (mobile data) | Uma (Jio + phone), Kesav (Airtel + neighbour's Jio) |
| Clients at Uma's | MacBook M5 (video call), phones (video / game / download), ESP32-S3 (IoT / slow 11b station) | Uma |
| Clients brought on test day | Galaxy Book5 360 (game), Vivobook 16X (download), phones (`docs/12`) | Kesav (test day only) |
| Builder machine | MacBook M5 16 GB: Kiro + UTM Ubuntu VM (lab while building) | Uma |
| Wi-Fi with airtime control (**optional**) | Borrowed GL.iNet Beryl AX (GL-MT3000) / Flint 2 (GL-MT6000) **or** ALFA AWUS036ACM (MT7612U) in the PC | Borrow list: `reference/borrow_list.md` |
| Small extras | USB-C(F)→USB-A(M) adapter or TP-Link UE300 (second Ethernet port), Cat6 cables, USB-C **data** cables, 16 GB+ USB stick | Local shop |

## 1. Ubuntu VM on the Windows PC (D14; Uma, about 1–1.5 h)

**Decision D14:** the LagLens gateway is an **Ubuntu 24.04 VM running on the PC's Windows**. Do **not** repartition the disk, shrink C: or install Ubuntu directly on the desktop without Uma's approval. If the VM cannot do real traffic control (gate below fails), stop, report the blocker in `HANDOFF.md`, and reassess with Uma before changing the install method.

1. **Back up** anything important on the PC.
2. Install a hypervisor that supports **bridged networking** and **USB passthrough**: VMware Workstation Player or VirtualBox (+ Extension Pack for USB 2/3). Note the choice and version in `HANDOFF.md`.
   - **Use VMware Workstation or VirtualBox, not Hyper-V.** Hyper-V/WSL2 conflict with them and give no USB passthrough or reliable bridging. If the hypervisor refuses to start, turn the Windows "Virtual Machine Platform"/Hyper-V features off.
   - **USB passthrough** to the VM: the tethered phone, the TP-Link UE300 and the ALFA AWUS036ACM (when used).
   - **Bridged adapter** on the PC's Ethernet port for the LAN.
   - **Labelling:** results from this setup are labelled **"REAL HOME (gateway in VM)"**.
   - **Limitation (list it in REPORT and the deck notes):** VM scheduling and virtual NIC/USB paths add timing noise to latency and jitter, so absolute numbers can differ from bare metal.
   - Enable CPU virtualisation (VT-x) in the BIOS if it is off.
3. Download **Ubuntu 24.04 LTS Server or Desktop (amd64)**. Create the VM: **4 vCPU, 8 GB RAM, 40 GB disk**, with **two virtual NICs**:
   - **NIC-LAN:** *Bridged* to the PC's physical Ethernet port (promiscuous mode: Allow All). This carries the client side.
   - **NIC-WAN:** the phone's USB-tethering interface, passed through as a **USB device** to the VM (Topology A), or a second bridged NIC for the fibre side (Topology B).
   - The Windows host must **not** also use these interfaces (turn off Internet Connection Sharing; do not bridge them in Windows). A Wi-Fi adapter on the host can stay on for Windows's own internet only.
4. Install Ubuntu in the VM with OpenSSH, update, and install the tools of §2:
   ```bash
   sudo apt update && sudo apt -y full-upgrade && sudo reboot
   ```
5. Run the **VM network verification gate** below, and record every result in `HANDOFF.md`.

### VM network verification gate (must pass before any REAL HOME test)

| # | Check (inside the VM unless noted) | Pass |
|---|---|---|
| G1 | `ip -br link` shows the LAN NIC and the WAN NIC | both present |
| G2 | Phone USB tethering appears as `usb0`/`enx…`, gets a DHCP address, and `curl -s https://1.1.1.1` works through it (`curl --interface <wan>`) | works |
| G3 | `sudo sysctl -w net.ipv4.ip_forward=1`; `sysctl net.ipv6.conf.all.forwarding=1` | value 1 |
| G4 | `sudo tc qdisc replace dev <lan-nic> root cake bandwidth 20mbit` and an IFB ingress redirect on the WAN NIC succeed (`tc -s qdisc show`); `sudo ethtool -K <nic> gro off gso off tso off` | no errors |
| G5 | **Real client traffic traverses the VM:** a client on the LAN (static IP or DHCP from the VM) runs `traceroute 1.1.1.1`; the first hop is the VM's LAN IP | VM is hop 1 |
| G6 | Shaping really bites: with CAKE at 5 Mbit on the WAN-side NIC, a client `iperf3` shows about 5 Mbit/s and the `tc -s` packet counters rise during the run | rate capped, counters rise |
| G7 | `deploy/reset.sh` (when written) removes all LagLens state and the client keeps internet access | clean |

- **All of G1–G7 pass →** REAL HOME results may be labelled **REAL HOME** and reported as real traffic shaping or routing.
- **Any gate fails →** do not claim real-world shaping or routing. Anything measured meanwhile is **EMULATED** (netns lab inside the VM) or "observation only". Write the blocker and what was tried in `HANDOFF.md`, tell Uma, and reassess before changing the install method (candidates, only with Uma's approval: a USB Ethernet adapter passed through to the VM, a different hypervisor, a spare SSD/USB-boot Ubuntu).

*Why Ubuntu at all:* Windows has no CAKE/tc and WSL2's kernel lacks the queueing modules. A VM with real NIC/USB access can run them; a VM behind the host's NAT cannot see client traffic.

## 1b. UTM Ubuntu VM on the Mac (lab while building, Uma, about 40 min, runs in the background)

1. Install **UTM** (mac.getutm.app). Download **Ubuntu Server 24.04 LTS for ARM64** (ubuntu.com/download/server/arm).
2. UTM → Create → **Virtualize** → Linux → the ISO. Give it **4 GB RAM, 4 CPU cores, 30 GB disk**, Shared Network.
3. Install it with OpenSSH enabled. Then in a Mac terminal: `ssh <user>@<vm-ip>`. Running VM commands from the Mac terminal is easiest.
4. In the VM: `sudo apt update && sudo apt -y full-upgrade`, then do §2 and §3 below. `git clone` the repo inside the VM, and `git pull` after every Kiro commit.
5. Use the VM for the lab (`lab/testbed.sh`), the daemon smoke tests (spec 04) and ML recording (spec 07). The **PC's Ubuntu VM** stays the real gateway and runs the full matrix (P5).
6. Watch the Mac's memory (`docs/11` §3). Pause the VM when it's not needed.

## 2. Install tools (about 10 min; on the UTM VM and on the PC's Ubuntu VM)

```bash
sudo apt install -y git python3 python3-venv python3-pip iproute2 iperf3 iputils-ping \
  nftables conntrack tcpdump iw dnsmasq ethtool jq curl flent netperf irtt
# If 'irtt' or 'flent' is not found, skip them for now and note it in HANDOFF.md.
git clone <your repo URL> && cd Tata-Elxsi-TELIPORT/laglens-build
python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip lightgbm scikit-learn numpy pandas matplotlib   # ML/analysis only
```

## 3. Verify kernel features and record versions (both VMs; must pass before P3)

```bash
# Kernel modules: all must load without error
sudo modprobe sch_cake sch_netem ifb act_ctinfo act_mirred nf_conntrack && echo MODULES_OK
# If sch_cake / act_ctinfo are missing:
sudo apt install -y linux-modules-extra-$(uname -r)    # then retry

# CAKE really works (dummy interface)
sudo ip link add d0 type dummy && sudo ip link set d0 up
sudo tc qdisc add dev d0 root cake bandwidth 10mbit diffserv4 && echo CAKE_OK
sudo tc -s -j qdisc show dev d0 | jq '.[0].tins | length'      # expect 4 (diffserv4)
sudo ip link del d0

# Connection accounting (needed for per-flow byte counters)
sudo sysctl -w net.netfilter.nf_conntrack_acct=1

# Versions → paste into HANDOFF.md
uname -r; lsb_release -ds; tc -V; nft --version; iw --version; iperf3 --version | head -1; python3 --version; conntrack --version
```

## 4. Lab baseline (EMULATED, P0/P1 in the PC's Ubuntu VM; can also run in the UTM VM)

```bash
cd lab
sudo DOWN=100mbit UP=20mbit BASE_DELAY=20ms ./testbed.sh up
for i in 1 2 3 4 5; do sudo ./testbed.sh run none; sudo ./testbed.sh run cake; done
sudo ./testbed.sh down
```
Each run writes `results/<time>-<mode>/summary.json`. Copy the folder to `../results/lab-baseline/` and commit **only** `summary.json`, `manifest.txt` and the text RTT files (small).

**Capture real tool outputs for the fixtures** while the testbed is up, during a `cake` run:
```bash
sudo ip netns exec ll-rtr tc -s -j qdisc show dev r1     > ../fixtures/real_tc_cake_r1.json
sudo ip netns exec ll-rtr tc -s -j qdisc show dev ifb-wan > ../fixtures/real_tc_cake_ifb.json
# testbed.sh up() already sets net.netfilter.nf_conntrack_acct=1 in ll-rtr, so the next
# line is no longer required for the testbed; it is kept here only for a manual fixture capture.
sudo ip netns exec ll-rtr sysctl -w net.netfilter.nf_conntrack_acct=1
sudo ip netns exec ll-rtr conntrack -L -o extended        > ../fixtures/real_conntrack.txt
sudo ip netns exec ll-cli ping -n -c 5 10.0.3.2           > ../fixtures/real_ping.txt
```
(`iw station dump` comes later, only if a Wi-Fi device is borrowed: `sudo iw dev <wlan> station dump > ../fixtures/real_iw_station_dump.txt`.)

## 5. Real-home topologies

> **Superseded 12 Dec 2026:** Topologies A to C below assume the desktop PC, Jio router, ESP32 and an AP. None of those are available. The current proposal is the Mac/UTM wired topology in §0b (PROPOSED, UNVERIFIED). Topology C (Wi-Fi airtime, S4) is **NOT TESTED**.

### Topology A: zero cost (one Ethernet port + phone)

```
Phone (Jio/Airtel SIM) ──USB tethering (passed to the VM)──► PC: Ubuntu VM (LagLens) ──bridged Ethernet──► Jio router used as Wi-Fi only ──► Mac, phones, ESP32
         WAN = usb0/enx…                    LAN = eno1 (192.168.29.2/24)       (its DHCP turned OFF)
```
1. Phone: Settings → Hotspot & tethering → **USB tethering** ON, and pass the phone's USB device through to the VM in the hypervisor. Find the interface in the VM with `ip -br link` (named like `usb0` or `enx…`). Windows must not claim it.
2. Jio router admin page: note its LAN subnet (often `192.168.29.0/24`, router `.1`), then **turn its DHCP server off**.
   - If DHCP can't be turned off, give the test clients a **static IP** with gateway = the PC (`192.168.29.2`) instead.
3. Pass the VM network verification gate (§1) first. Then run `deploy/pc_gateway_setup.sh` (written in spec 04, task 7) inside the VM. It:
   - sets the PC's LAN IP to `192.168.29.2/24`;
   - enables IPv4/IPv6 forwarding;
   - adds NAT (masquerade) on the WAN;
   - starts dnsmasq DHCP on the LAN (range `.100–.200`, gateway and DNS = PC).
4. Check: a phone on the Jio Wi-Fi gets a `.1xx` address with gateway `.2`, and `traceroute 1.1.1.1` shows the PC as the first hop.

This gives every scenario except Wi-Fi airtime control: the **Add-on box / Partial** level.

### Topology B: Jio fibre + phone as two WANs (needs a second Ethernet port; conditional, D2)

```
Jio router LAN port ──eno1──┐
Phone ──USB tethering───────┼──► PC (LagLens) ──enx (UE300 or USB-C adapter)──► AP (borrowed) or switch ──► clients
```
- WAN-1 = Jio (double NAT is fine).
- WAN-2 = phone.
- The LAN goes through the second Ethernet port.
- Needed for **S5 (move bulk download to the second connection)**.
- **Conditional (D2/D5):** build Topology A first. Use B only if the adapter is in hand **and** B is verified to work (both WANs pass G1–G6, the second port passes through to the VM). S5 is included only if B works by **Fri 11 Dec, 22:00**; otherwise S5 is documented as future work. Record the outcome in `HANDOFF.md`.
- Use **Jio fibre** for data-intensive runs and as WAN-1 here (D4); the phone SIM is for essential mobile-WAN tests only (D17).

### Topology C: Full level (Wi-Fi airtime), only if compatible hardware is available and verified (D3)

Availability is not yet confirmed. Check by **Fri 11 Dec, 18:00**. If the device is missing or fails the `iw phy` check below, proceed at the **PARTIAL** level (locate + advice).

- **Beryl AX / Flint 2 as a plain AP behind the PC** (on the LAN port):
  - OpenWrt/GL.iNet web UI → set **Access Point mode** (or disable DHCP/NAT and bridge LAN+Wi-Fi).
  - SSH in and check:
    ```bash
    iw phy | grep -iE 'AIRTIME_FAIRNESS|AQL'          # must print both
    iw dev <wlan> station dump | grep -i 'airtime weight'
    ```
  - In `/etc/config/wireless`, keep **`airtime_mode 0`**. Modes 2/3 overwrite our per-station weights (`reference/wifi_band_ssid_settings.md`).
  - The PC controls it over SSH (key login, no password in git): `ssh root@<ap> iw dev <wlan> station set <MAC> airtime_weight <w>`.
- **ALFA AWUS036ACM in the PC:** `hostapd` on the ALFA (5 GHz, WPA2), bridged with the LAN port into `br-lan`. Run the same `iw phy` check locally.
- Clients for the airtime test: a fast laptop/phone on 5 GHz + the **ESP32 forced to 802.11b** on 2.4 GHz (slow station hogging airtime).

## 6. Safety on the real gateway

- Always keep a way back: `sudo python3 -m laglens --safe-mode` (static CAKE), and `deploy/reset.sh` (removes all LagLens qdiscs, nft table and ip rules). Both are written in spec 04, task 7.
- Mobile data (D17): **hard limit 2 GB per SIM per test day**, cumulative, counted separately for each SIM. Log the bytes used per run in `results/<date>/data_usage.csv`, keep the running total, and stop before the limit. Run data-heavy experiments on Jio fibre. See `docs/04` §6.
- Never commit real MAC addresses, Wi-Fi passwords or phone numbers. `configs/home_pc.json` uses placeholders; the real file is `configs/home_pc.local.json` (git-ignored).
