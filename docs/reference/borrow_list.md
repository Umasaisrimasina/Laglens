# 09 · Borrow list for Round 2 (5 Dec 2026)

Team Freaks already owns: the i7-8700 PC (LagLens gateway), MacBook M5, Galaxy Book5 360, ASUS Vivobook 16X (RTX 3050), ESP32-S3 Mini, Jio and Airtel routers, phones with Jio and Airtel SIMs, and 3 USB-C Ethernet adapters. **Everything below is extra.** Items are listed by how much they help the demo.

## The one rule for any Wi-Fi router or adapter

It must have a **MediaTek Wi-Fi chip that uses the Linux `mt76` driver** (e.g. MT7612U, MT7905/MT7975, MT7915, MT7976/MT7981, MT7986) **and** be supported by OpenWrt. That is what gives per-device Wi-Fi airtime control.
- Qualcomm (ath11k/ath12k) and Broadcom chips don't offer per-device airtime weights.
- Most ISP-supplied routers can't run OpenWrt.

## A. Wi-Fi access point (most important; one is enough, two allow a roaming demo)

| Priority | Ask for (exact model) | Key specs | Links |
|---|---|---|---|
| **1** | **GL.iNet Beryl AX, model GL-MT3000** | MediaTek MT7981B dual-core 1.3 GHz; 512 MB RAM; Wi-Fi 6 AX3000 (2.4 + 5 GHz); 1 × 2.5 GbE WAN + 1 × 1 GbE LAN; USB 3.0; USB-C power. Ships with GL.iNet's OpenWrt-based firmware; stock OpenWrt supported | [Official page](https://www.gl-inet.com/products/gl-mt3000/) · [OpenWrt page](https://openwrt.org/toh/gl.inet/gl-mt3000) · [Amazon.in search](https://www.amazon.in/s?k=GL.iNet+GL-MT3000+Beryl+AX) |
| **1 (equal)** | **GL.iNet Flint 2, model GL-MT6000** | MediaTek MT7986A quad-core 2.0 GHz; 1 GB RAM; Wi-Fi 6 AX6000; 2 × 2.5 GbE + 4 × 1 GbE; USB 3.0. Stock OpenWrt supported | [Official page](https://www.gl-inet.com/products/gl-mt6000/) · [OpenWrt page](https://openwrt.org/toh/gl.inet/gl-mt6000) · [Amazon.in search](https://www.amazon.in/s?k=GL.iNet+GL-MT6000+Flint+2) |
| **2** | **ALFA Network AWUS036ACM** (USB Wi-Fi adapter) | MediaTek **MT7612U**, 2×2 802.11ac (AC1200), dual band, 2 × 5 dBi antennas, USB 3.0. In-kernel Linux driver; good AP mode. Turns the PC itself into the access point | [Official page](https://alfa.com.tw/products/awus036acm) · [Amazon.in search](https://www.amazon.in/s?k=Alfa+AWUS036ACM) |
| 3 (only if the lender already has one) | **Xiaomi AX3000T** (RD03 or RD23) | MT7981 + MT7976C; OpenWrt supported, but flashing is fiddly (patcher tool or serial). Only if the owner is fine with re-flashing | [OpenWrt page](https://openwrt.org/toh/xiaomi/ax3000t) |
| 3 | **Linksys E8450 / Belkin RT3200** | MT7622 + MT7915; well-supported OpenWrt router (needs a UBI installer step) | [OpenWrt page](https://openwrt.org/toh/linksys/e8450) |
| 3 | **TP-Link Archer AX23**: **only hardware version v1 or v1.20** (check the label on the bottom) | MT7621 + MT7905/MT7975. **v2 is a different (Qualcomm) design with no OpenWrt support** | [OpenWrt page (v1)](https://openwrt.org/toh/tp-link/archer_ax23_v1) |

## B. Networking accessories

| Ask for | Specs | Why | Links |
|---|---|---|---|
| **TP-Link UE300** ×1–2 | USB 3.0 Type-A → Gigabit Ethernet, driver-free on Linux | Extra Ethernet ports on the PC (LAN to the access point, second WAN) | [Reliance Digital](https://www.reliancedigital.in/tp-link-ue300-v2-usb-3-0-to-gigabit-ethernet-network-adapter/p/491998240) · [Flipkart](https://www.flipkart.com/tp-link-ue300-ethernet-network-adapter-lan/p/itmegg7cbn9hq4mh) |
| **TP-Link TL-SG105E** (optional) | 5-port gigabit **Easy Smart** switch with **port mirroring** and VLANs | Connect wired clients; mirror a port for clean packet captures | [Flipkart](https://www.flipkart.com/tp-link-tl-sg105e-5-port-gigabit-easy-smart-network-switch/p/itm55326218ebd02) · [TP-Link](https://www.tp-link.com/us/products/details/tl-sg105e.html) |
| Cat6 patch cables ×4 (1–2 m) | — | PC ↔ router ↔ AP ↔ switch | Any shop |
| USB-C **data** cables ×2 (not charge-only) | — | Phone USB tethering into the PC (Jio and Airtel WANs) | Any shop |
| USB stick, 16 GB or more | — | Ubuntu installer for the PC | Any shop |

## C. Extra test clients (optional; make the demo repeatable)

| Ask for | Why | Link |
|---|---|---|
| **Raspberry Pi 5 or Pi 4 Model B (4 GB+)** with official power supply + 32 GB microSD | A scripted Wi-Fi client running iperf3/irtt, so "the download" is identical every run | [Raspberry Pi 5](https://www.raspberrypi.com/products/raspberry-pi-5/) |
| 1–2 extra **ESP32 or ESP32-S3 dev boards** | More slow/IoT stations for the Wi-Fi airtime-hog scenario | Any ESP32 DevKit |
| A spare Android phone | Extra client (video call / streaming) | — |
| Fire TV Stick, Chromecast or a smart TV (optional) | Real "movie buffers" client | — |

## D. Optional: a real 5G home connection

| Ask for | Why |
|---|---|
| An active **Jio AirFiber** or **Airtel Xstream AirFiber** (5G FWA) unit, **only with the owner's permission** | About 13.7 M Indian homes use 5G FWA (October 2026 TRAI data), and its speed varies constantly. It's the perfect real WAN for showing LagLens adapting |

## E. Video recording (3-minute video)

| Ask for | Why |
|---|---|
| Clip-on lavalier mic (e.g. BOYA BY-M1) + phone tripod | Clear voice-over and a steady shot of the setup |

## Do NOT borrow (won't work for the Wi-Fi part)

- Routers with **Qualcomm** or **Broadcom** Wi-Fi: e.g. GL.iNet Slate AX (GL-AXT1800), Archer AX23 **v2**, most ISP routers.
- **MT7921AU** USB adapters (e.g. ALFA AWUS036AXML): AP-mode crashes are reported.
- Realtek USB Wi-Fi adapters: they need out-of-kernel drivers.

## Check on arrival (5 minutes)

On the router (OpenWrt) or the PC (with the ALFA adapter):

```bash
iw phy | grep -iE 'AIRTIME_FAIRNESS|AQL'      # must print something
iw list | grep -A10 'Supported interface modes' | grep -i ' AP'
```
