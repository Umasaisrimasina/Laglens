# 02 Sense: design

- `laglens/parsers/{tc,ping,iw,conntrack,iperf3,irtt}.py`: pure functions (`parse_cake_json`, `parse_ping`, `parse_iw_station_dump`, `parse_conntrack`, `parse_iperf3_goodput_mbps`, `parse_irtt_rtts_ms`).
- `laglens/sense/collector.py`:
  - `Collector(cfg, shell, clock=time.time)`;
  - `.sample() -> Sample`.
  - Keeps the previous counters (interfaces, flows) for the deltas.
  - Flow key `proto|lan_ip|lan_port|remote_ip|remote_port`. "LAN-originated" = orig src within `lan_cidr4`/`lan_cidr6`.
  - `busy_frac` = seconds with > 1 Mbps / seconds seen.
- Concurrency: a `concurrent.futures.ThreadPoolExecutor(max_workers=8)` for pings and reads; per-call timeout 1 s.
- `/proc/self/stat` delta for CPU %.
- Spec: `docs/02` §5.4. Fixtures: `fixtures/` (+ `real_*` after the PC capture).
