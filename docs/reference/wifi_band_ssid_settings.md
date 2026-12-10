# CS3: separate SSIDs and smart 2.4 / 5 GHz use

*29 Oct 2026. Part of the LagLens Wi-Fi layer (`02_cs3_innovation_playbook.md`).*

**Source tags**
- **[V]**: read directly. The OpenWrt option names come from the v25.12.6 wireless JSON schemas (`package/network/config/wifi-scripts/files-ucode/usr/share/schema/`).
- **[S]**: from search summaries.
- **[K]**: background knowledge.

## 1. Short answer

Splitting traffic by band helps, but **the gain is airtime, not router CPU**.

**Why it helps**
- A dual-band router has **two independent radios on two channels**, so it really does have two parallel "lanes".
- One slow or far-away device on a band uses a lot of airtime and slows everyone else on that band. This is the 802.11 "performance anomaly" (see *Ending the Anomaly*, USENIX ATC '17).
- So the gain comes from keeping slow, legacy or IoT devices off the band where fast, latency-sensitive devices live. The fast lane then stays fast.

**Separate SSIDs by themselves don't make anything faster:**
- Every extra SSID sends its own beacons, at the lowest basic rate.
  - A vendor estimate is about **2.3% of airtime per SSID at 1 Mbps on 2.4 GHz**. That falls to about 0.2% at 12 Mbps.
  - Andrew von Nagy's calculator gives much smaller figures. The difference comes down to assumptions about the inputs.
  - Sources: [Purple beacon calculator](https://www.purple.ai/en-gb/wifitools/beacon-overhead-calculator), [Purple blog](https://www.purple.ai/en-us/blogs/the-great-wifi-myth-do-extra-ssids-really-slow-you-down) [S].
- So: **at most 2–3 SSIDs per radio**, and switch off the legacy 802.11b rates. That second step is the bigger lever.
- Devices on a band-locked SSID **cannot move to the other band by themselves**. A laptop locked to 5 GHz in a far room gets *worse* service, because 5 GHz has shorter range [K].

**Router CPU** is mostly spent on NAT, firewall and especially **CAKE shaping**, not on SSIDs. More SSIDs add only small hostapd and beacon overhead [K]. The real CPU levers are elsewhere: CAKE versus fq_codel, cake_mq, and offload (see `04_cs3_open_source_landscape.md`).

## 2. Recommended layout: hybrid, not "one SSID per band"

| SSID | Bands | Who goes there | Policy | Why |
|---|---|---|---|---|
| **Home** (main) | 2.4 + 5 GHz, same name | Phones, laptops, tablets (devices that move around) | 802.11k/v + steering (usteer or DAWN), MBO | They roam and get steered to the best band for *where they are* |
| **Home-IoT** | 2.4 GHz only | Smart plugs, cameras, bulbs (many are 2.4-only [K]) | Client isolation, own VLAN, low airtime weight, multicast→unicast, default CAKE tin Best-Effort/Bulk | Keeps IoT chatter off 5 GHz, and adds a security boundary |
| **Home-Fast** (optional) | 5 GHz only | Fixed, near-AP, high-value devices: desk PC, console, TV in the same room | Higher airtime weight; eligible for Voice/Video tins | Predictable low latency for stationary devices |
| **Guest** (optional) | Either | Visitors | Lower per-station weight (set by LagLens), isolation | Can't hog the air |

Keep the total per radio at 3 or fewer.

## 3. OpenWrt 25.12 configuration

Option names were checked against the official schema [V].

```
config wifi-device 'radio0'            # 2.4 GHz
    option band '2g'
    option htmode 'HE20'               # 20 MHz on 2.4 GHz, channels 1/6/11
    option cell_density '2'            # 2.4 GHz: basic rates 12/24 Mbps -> less beacon airtime
    option legacy_rates '0'            # 802.11b rates off (already the OpenWrt default)
    option airtime_mode '0'            # hostapd leaves weights alone; LagLens is the ONLY owner
                                       # (modes 2/3 recompute weights on a timer and overwrite iw changes)

config wifi-device 'radio1'            # 5 GHz
    option band '5g'
    option htmode 'HE80'               # prefer non-DFS channels 36-48 for demo stability
    option cell_density '1'
    option airtime_mode '0'

config wifi-iface 'home2g'             # same SSID on both radios -> steering possible
    option device 'radio0'
    option ssid 'Home'
    option ieee80211k '1'
    option bss_transition '1'          # 802.11v BSS Transition Management
    option mbo '1'
config wifi-iface 'home5g'
    option device 'radio1'
    option ssid 'Home'
    option ieee80211k '1'
    option bss_transition '1'
    option mbo '1'

config wifi-iface 'iot'
    option device 'radio0'
    option ssid 'Home-IoT'
    option network 'iot'               # separate VLAN/subnet -> separate CAKE/DSCP default
    option encryption 'psk2'           # WPA2 only: many IoT devices fail on WPA3/transition/PMF
    option isolate '1'
    option multicast_to_unicast '1'
    # IoT stations get weight 128 from LagLens (never below 128 -> no starvation)
```

**Notes**
- **`airtime_mode` values** are 0 off, 1 static, 2 per-BSS dynamic, and 3 per-BSS limit [V, hostapd.conf].
  - In modes 2 and 3, hostapd recomputes station weights every `airtime_update_interval` (200 ms), so it overwrites any `iw` change [V].
  - **Pick exactly one owner of the weights:**
    - Mode 0 plus LagLens (recommended), or
    - Mode 3 for a fixed IoT cap with no live per-station changes.
- **Per-station weights** can be changed live with `iw dev <if> station set <MAC> airtime_weight <w>` or `ubus call hostapd.<if> update_airtime`. The default weight is 256.
  - Limit LagLens to a whitelist of values, {128, 256, 512, 1024}.
  - Give every weight change a TTL back to 256 [V].
- **Weights only work on some drivers.** nl80211 refuses them (`EOPNOTSUPP`) unless the driver advertises `AIRTIME_FAIRNESS` [V].
  - **Supported:** mt76 (MediaTek), ath9k, and ath10k (conditionally).
  - **Not supported:** mainline **ath11k/ath12k** (Qualcomm Wi-Fi 6/7) and Broadcom.
  - Detect support with `iw phy`. Without it, fall back to DSCP/tc-only actions.
- **Turn MediaTek WED offload off** if you want AQL and airtime fairness to apply [S].
- **Lower AQL for latency-critical stations only.** Use the per-station `…/stations/<MAC>/aql` debugfs file rather than the global setting [V].
- **MAC addresses change.** iOS and Android may use rotating private MACs, so re-bind each device's policy on every association (hostapd `sta-connected` event) [S].
- **Weak-signal options:** `rssi_reject_assoc_rssi` and `rssi_ignore_probe_request` stop a far device from joining the weaker band. Use them with care [V].

## 4. Making it CS3-worthy: use-aware band selection (the "AI vs baseline" part)

**The usual rule is "5 GHz-capable → 5 GHz"**, which is how RSSI-threshold band steering behaves by default. That is the **deterministic baseline**. It is wrong in two common cases:
- a call laptop at the far end of the house, where 2.4 GHz may give **lower delay and fewer retries** than a weak 5 GHz link;
- a 2.4 GHz band that is already full of IoT devices and a slow TV, where moving one more device onto it hurts everyone there.

**LagLens version: choose the band per device, based on its use and its link**

**Inputs** (all from headers and driver counters, no payload):
- From `iw station dump`:
  - signal
  - tx/rx bitrate
  - expected throughput
  - retries/failures
  - airtime (per-station debugfs)
- The flow classifier's label for the device (call, game, streaming, bulk, IoT).
- Each band's load: airtime used and number of backlogged stations.

**Decision:** predict the latency and throughput this device would get on each band, given its use. If the gain is clear and confident, request a move with **802.11v BSS Transition** (`bss_transition`).

**Bounded and reversible (K10)**
- Clients may refuse 11v; Intel and Apple devices often ignore it [S]. Steering is a *request*, so always **verify after moving**.
- Rate-limit moves: at most one per device per N minutes, with hysteresis.
- If QoE gets worse, request a move back, and blacklist that decision for the device.

**Intent hook (C5):** "prioritise my work call" can (a) raise the laptop's airtime weight on its current band, and (b) offer a band move if the model predicts a clear benefit.

**What to measure.** Compare these four setups:

| Setup | Description |
|---|---|
| A | One SSID on both bands, no steering |
| B | Separate SSIDs per band, assigned by hand |
| C | One SSID with usteer RSSI steering (the baseline) |
| D | Hybrid SSIDs + use-aware steering + per-SSID/per-station airtime + legacy rates off (ours) |

**Metrics:**
- p95 latency and jitter of the call
- per-device throughput
- airtime share per station
- retries
- Jain's index over airtime
- 11v acceptance rate
- number of roams and flaps

## 5. Feasibility and caveats

- **Emulation has a band blind spot.** `wmediumd`'s rate table is hard-coded to 802.11a OFDM rates [S], and the setup has no real 2.4 vs 5 GHz propagation difference. Emulation can test the *logic*, labelled as emulation (K8). Showing the *band benefit* needs **a real dual-band router**, e.g. an MT7981/mt76 OpenWrt device, which is dual-band with airtime support.
- **Competitors don't cover this.** The strongest public CS3 rivals state that they do not manage Wi-Fi airtime (`02_cs3_innovation_playbook.md` §2). That leaves band, SSID and airtime policy open.
- **Regulatory context (India).** Linux's regulatory database lists 5150–5350 and 5725–5875 MHz for India. The **lower 6 GHz band (5925–6425 MHz) was delicensed for indoor Wi-Fi around Jan 2026**: low-power indoor up to 30 dBm EIRP, very-low-power 14 dBm [S] ([wireless-regdb patch](https://lists.infradead.org/pipermail/wireless-regdb/2026-January/001822.html), [India TV News](https://www.indiatvnews.com/technology/news/government-allows-wi-fi-6e-and-wi-fi-7-in-india-by-de-licensing-6-ghz-spectrum-2026-01-21-1026902)). Check the official DoT gazette before quoting exact limits.
- **Future-proofing (O9).** Wi-Fi 6E/7 adds a third band, and Wi-Fi 7 Multi-Link Operation lets one device use several bands at once [K]. Band-locked SSIDs then matter less, and per-link, use-aware policy matters more. Say so on the slide: your policy engine is band-agnostic.
- **Fit with the judges' vocabulary:**
  - EasyMesh steering and policies (prplMesh, RDK unified-wifi-mesh).
  - TR-181 `Device.WiFi.DataElements…STA.EstMACDataRateDownlink/Uplink`, which is a standard per-station throughput estimate.
  - TR-181 has **no standard airtime-weight parameter**, so propose an `X_` vendor extension (see `04_cs3_open_source_landscape.md`).
