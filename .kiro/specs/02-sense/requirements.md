# 02 Sense (MONITOR): requirements

1. THE SYSTEM SHALL parse `tc -s -j qdisc` output into `Tin` objects (cake qdiscs only, diffserv4 tin names) per `fixtures/EXPECTED.md`.
2. THE SYSTEM SHALL parse `ping` output into an RTT in ms, or None when lost.
3. THE SYSTEM SHALL parse `iw dev <wlan> station dump` into `Station` objects (signal, tx bitrate, packets, retries, failed, tx duration, airtime weight).
4. THE SYSTEM SHALL parse `conntrack -L -o extended` into flow records (proto, family, orig/reply addresses, ports, packets, bytes, mark), ignoring non-TCP/UDP.
5. THE SYSTEM SHALL parse iperf3 JSON (goodput) and irtt JSON (RTT list) for the analysis.
6. EVERY interval THE SYSTEM SHALL produce a `Sample`:
   - WAN rx/tx bits/s from `/sys/class/net/*/statistics`;
   - WAN probe RTT + loss over the last 10 probes;
   - device home-leg RTT;
   - tins per WAN and IFB;
   - stations (if Wi-Fi configured);
   - LAN-originated flows with per-interval kbps/pps/size, duration and busy_frac;
   - own CPU %.
7. WHEN one source fails THE SYSTEM SHALL leave that field empty or None, log at most one `error` per source per minute, and still return a Sample.
8. Probes SHALL run concurrently so one lost probe can't stall the loop beyond the interval.
