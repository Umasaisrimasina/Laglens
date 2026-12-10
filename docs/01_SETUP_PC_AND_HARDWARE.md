# 01 · Setup: the PC, tools, topologies, Wi-Fi, checks

This setup guide doubles as a brief deliverable: "prerequisites, exact versions, commands, configuration and verification steps". Record the **exact versions** you actually install in `HANDOFF.md` (output of the version commands in §3).

## 0. Devices

| Role | Device | Where |
|---|---|---|
| **LagLens gateway** | Desktop PC: i7-8700 (6C/12T), 24 GB RAM, 512 GB NVMe, GT 1030 (not needed) | Uma |
| Lab (EMULATED) | The same PC, network namespaces | Uma |
| WAN options | Jio router (fibre); Jio/Airtel phones on USB tethering (mobile data) | Uma (Jio + phone), Kesav (Airtel + neighbour's Jio) |
| Clients at Uma's | MacBook M5 (video call), phones (video / game / download), ESP32-S3 (IoT / slow 11b station) | Uma |
| Clients brought on test day | Galaxy Book5 360 (game), Vivobook 16X (download), phones (`docs/12`) | Kesav (test day only) |
| Builder machine | MacBook M5 16 GB: Kiro + UTM Ubuntu VM (lab while building) | Uma |
| Wi-Fi with airtime control (**optional**) | Borrowed GL.iNet Beryl AX (GL-MT3000) / Flint 2 (GL-MT6000) **or** ALFA AWUS036ACM (MT7612U) in the PC | Borrow list: `reference/borrow_list.md` |
| Small extras | USB-C(F)→USB-A(M) adapter or TP-Link UE300 (second Ethernet port), Cat6 cables, USB-C **data** cables, 16 GB+ USB stick | Local shop |

## 1. Install Ubuntu on the PC (dual boot, Uma, about 1–1.5 h)

1. **Back up** anything important on the PC.
2. In Windows:
   - turn off **BitLocker** if it is on (Settings → Privacy & security → Device encryption);
   - turn off **Fast Startup** (Control Panel → Power Options → "Choose what the power buttons do").
3. Disk Management → right-click C: → **Shrink Volume** by about **80 GB** (81920 MB). Leave the space unallocated.
4. Download **Ubuntu 24.04 LTS Desktop** (ubuntu.com) and write it to the USB stick with **Rufus** (GPT, UEFI).
5. Boot from the USB (F12/F11/Esc boot menu) → "Install Ubuntu" → **"Install alongside Windows Boot Manager"** (or "Something else" → use the free space) → finish → reboot → pick Ubuntu in GRUB.
6. Connect it to the internet (Jio router via Ethernet, or phone USB tethering) and update:
   ```bash
   sudo apt update && sudo apt -y full-upgrade && sudo reboot
   ```

*Why native Ubuntu:* Windows has no CAKE/tc. WSL2's kernel lacks the queueing modules. A VM is fine for the lab, but not for the real gateway.

## 1b. UTM Ubuntu VM on the Mac (lab while building, Uma, about 40 min, runs in the background)

1. Install **UTM** (mac.getutm.app). Download **Ubuntu Server 24.04 LTS for ARM64** (ubuntu.com/download/server/arm).
2. UTM → Create → **Virtualize** → Linux → the ISO. Give it **4 GB RAM, 4 CPU cores, 30 GB disk**, Shared Network.
3. Install it with OpenSSH enabled. Then in a Mac terminal: `ssh <user>@<vm-ip>`. Running VM commands from the Mac terminal is easiest.
4. In the VM: `sudo apt update && sudo apt -y full-upgrade`, then do §2 and §3 below. `git clone` the repo inside the VM, and `git pull` after every Kiro commit.
5. Use the VM for the lab (`lab/testbed.sh`), the daemon smoke tests (spec 04) and ML recording (spec 07). The **PC** stays the real gateway and runs the full matrix (P5).
6. Watch the Mac's memory (`docs/11` §3). Pause the VM when it's not needed.

## 2. Install tools (about 10 min; on the VM and on the PC)

```bash
sudo apt install -y git python3 python3-venv python3-pip iproute2 iperf3 iputils-ping \
  nftables conntrack tcpdump iw dnsmasq ethtool jq curl flent netperf irtt
# If 'irtt' or 'flent' is not found, skip them for now and note it in HANDOFF.md.
git clone <your repo URL> && cd Tata-Elxsi-TELIPORT/laglens-build
python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip lightgbm scikit-learn numpy pandas matplotlib   # ML/analysis only
```

## 3. Verify kernel features and record versions (VM and PC; must pass before P3)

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

## 4. Lab baseline (EMULATED, P0/P1 on the PC; can also run in the VM)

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
sudo ip netns exec ll-rtr sysctl -w net.netfilter.nf_conntrack_acct=1
sudo ip netns exec ll-rtr conntrack -L -o extended        > ../fixtures/real_conntrack.txt
sudo ip netns exec ll-cli ping -n -c 5 10.0.3.2           > ../fixtures/real_ping.txt
```
(`iw station dump` comes later, only if a Wi-Fi device is borrowed: `sudo iw dev <wlan> station dump > ../fixtures/real_iw_station_dump.txt`.)

## 5. Real-home topologies

### Topology A: zero cost (one Ethernet port + phone)

```
Phone (Jio/Airtel SIM) ──USB tethering──► PC (Ubuntu, LagLens) ──Ethernet──► Jio router used as Wi-Fi only ──► Mac, phones, ESP32
         WAN = usb0/enx…                    LAN = eno1 (192.168.29.2/24)       (its DHCP turned OFF)
```
1. Phone: Settings → Hotspot & tethering → **USB tethering** ON. Find the interface with `ip -br link` (named like `usb0` or `enx…`).
2. Jio router admin page: note its LAN subnet (often `192.168.29.0/24`, router `.1`), then **turn its DHCP server off**.
   - If DHCP can't be turned off, give the test clients a **static IP** with gateway = the PC (`192.168.29.2`) instead.
3. Run `deploy/pc_gateway_setup.sh` (written in spec 04, task 7). It:
   - sets the PC's LAN IP to `192.168.29.2/24`;
   - enables IPv4/IPv6 forwarding;
   - adds NAT (masquerade) on the WAN;
   - starts dnsmasq DHCP on the LAN (range `.100–.200`, gateway and DNS = PC).
4. Check: a phone on the Jio Wi-Fi gets a `.1xx` address with gateway `.2`, and `traceroute 1.1.1.1` shows the PC as the first hop.

This gives every scenario except Wi-Fi airtime control: the **Add-on box / Partial** level.

### Topology B: Jio fibre + phone as two WANs (needs a second Ethernet port)

```
Jio router LAN port ──eno1──┐
Phone ──USB tethering───────┼──► PC (LagLens) ──enx (UE300 or USB-C adapter)──► AP (borrowed) or switch ──► clients
```
- WAN-1 = Jio (double NAT is fine).
- WAN-2 = phone.
- The LAN goes through the second Ethernet port.
- Needed for **S5 (move bulk download to the second connection)**.

### Topology C: Full level (Wi-Fi airtime), if a device is borrowed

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
- Mobile data: log the bytes used per run and keep real-SIM runs short (2–3 min).
- Never commit real MAC addresses, Wi-Fi passwords or phone numbers. `configs/home_pc.json` uses placeholders; the real file is `configs/home_pc.local.json` (git-ignored).
