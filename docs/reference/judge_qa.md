# 06 · Anticipated judge questions (prepare answers; some shape slide wording)

| # | Question | Short answer (with source doc) |
|---|---|---|
| 1 | CAKE already does fair queueing. Why do you need AI? | CAKE protects *light* flows on the *line*. It can't see Wi-Fi contention, can't tell a heavy interactive flow from bulk without marks, and needs a correct rate. Our AI does three bounded jobs (class, bottleneck, capacity), each measured against a deterministic baseline; where rules suffice we say so (`research/02`, `08` §S2/S4/S5) |
| 2 | How do you classify encrypted traffic without payload? | First-N packet sizes, timing, direction, pps and burst periodicity, plus concurrent flows per host. LightGBM with calibrated confidence and abstain. No IP or port features in the model, to avoid leakage. DPI only offline for labels (`08` §S2) |
| 3 | What if the classifier is wrong? | Abstain → Best-Effort; per-class precision targets; user correction applies to live flows; corrections are audited before retraining (`08` §S3) |
| 4 | How do you prevent starvation? | CAKE diffserv4 tin thresholds (Voice 25 %, Video 50 %, Bulk 6.25 % floor), per-host fairness, ≤2 boosts with TTL, Jain's index monitored (`08` §A4/S6) |
| 5 | How is rollback safe? | Changes are runtime-only until a health predicate confirms. Last-known-good + watchdog; reboot = static CAKE baseline. Avoids LuCI's "confirmer disconnected" trap (`08` §S8) |
| 6 | Why not just use cake-autorate? | It is our baseline. We add change-point step detection, an intent-aware delay target and one-way delay per direction, and we report where we beat it, or don't (`08` §S4) |
| 7 | How do you know it's Wi-Fi, not the ISP? | Split-RTT at the router: home leg vs internet leg per device, plus retries, MCS and airtime. Validated on injected faults (`08` §S5, `research/tools/split_rtt.py`) |
| 8 | Does Wi-Fi airtime control work on real routers? | Yes on mt76/ath9k/ath10k; not on ath11k/ath12k/Broadcom (nl80211 returns EOPNOTSUPP). We check capability and fall back to DSCP→WMM (`08` §A5) |
| 9 | UDP games and calls have no TCP timestamps. Then what? | irtt active probes (OWD, jitter, loss), plus header-only QoE estimates (vcaml) and WebRTC stats in the lab (`08` §S1/S9) |
| 10 | CPU cost on a cheap router? | CAKE is single-core; we report CPU per core at line rate. No `cake_mq` on 25.12 (#22344). Analytics can run off-box (`08` §A3) |
| 11 | IPv6? | CAKE, nftables, ePPing and routing are dual-stack; Jio's /64-only case is handled (`08` §A1) |
| 12 | How does this fit Tata Elxsi? | RDK-B/prplOS plugin; TR-181 Device.QoS mapping + USP (OBUSPA); proposed X_ extension for CAKE/airtime; operator QoE telemetry for iCX-style truck-roll reduction (`08` §P4) |
| 13 | What is emulated vs real? | Testbed is netns (labelled). Wi-Fi is tested on a real mt76 router. Real WebRTC/DASH clients. Limitations listed (`07` §6) |
| 14 | Why not bond a phone hotspot for more speed? | Bonding adds relay latency. We steer *per class* (interactive on the stable path, bulk on the other within a data budget) (`05`, `09`) |
| 15 | Separate SSIDs: do they help? | Only for airtime and isolation: an IoT 2.4 GHz WPA2 SSID with a low airtime weight. They don't reduce router CPU, and each extra SSID costs beacon airtime (`06`) |
| 16 | Privacy? | No payload, no decryption, no browsing logs. Only class-level telemetry leaves the device, and the endpoint agent is opt-in |
| 17 | Why is your demo credible if it's emulated? | Seeded, repeated, A/A noise runs; exact versions; impairment files; plus a real-router Wi-Fi test |
