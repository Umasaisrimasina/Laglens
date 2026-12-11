# ESP32 slow station (scenario S4)

An ESP32-S3 that joins the 2.4 GHz test SSID, is forced to **802.11b only**, and downloads
continuously from the PC. A slow b-rate station holds the air for long, which is the
"airtime hog" that LagLens should find (locate + advice, or the AIRTIME action at FULL).

## Setup

1. Arduino IDE with the "esp32 by Espressif" board package; board "ESP32S3 Dev Module".
2. `cp secrets.example.h secrets.h` and fill in SSID, password, server IP and port.
   `secrets.h` is git-ignored (`.gitignore`); only `secrets.example.h` is committed.
3. Flash `esp32_slow_station.ino`. The serial monitor (115200) shows join, RSSI and bytes received.

## Traffic source on the PC

The sketch needs a plain TCP source, not iperf3:

```
head -c 2G /dev/zero | nc -l 5001          # BSD nc;  GNU/openbsd nc: nc -l -p 5001
```

Run it for the S4 window only and stop it afterwards. The download is unbounded, so run S4 on the fibre WAN, never on a SIM (D17).

## Notes

- 2.4 GHz only (the ESP32 has no 5 GHz). The AP must allow 802.11b rates.
- Not tested on hardware yet (test day). If `WIFI_PROTOCOL_11B` is unavailable in your
  board package version, check `esp_wifi_set_protocol` in the ESP-IDF docs.
- Never commit `secrets.h`, SSIDs or passwords.
