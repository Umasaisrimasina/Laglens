# Expected parse results (assert these in tests)

## synthetic_tc_cake_ifb.json → `parse_cake_json`
- Only the `cake` qdisc is used (the `ingress` entry is ignored) → **4 tins**, names `Bulk, Best Effort, Video, Voice` (diffserv4 order).
- Best Effort: `backlog_bytes=30280`, `avg_delay_us=6200`, `peak_delay_us=14500`, `drops=321`, `bulk_flows=4`.
- Voice: `avg_delay_us=150`, `sparse_flows=2`, `drops=0`.

## synthetic_ping.txt → `parse_ping` = **21.4**; synthetic_ping_lost.txt → **None**

## synthetic_iw_station_dump.txt → `parse_iw_station_dump`
- 2 stations.
- `00:00:5e:00:53:01`: signal −48, tx_bitrate 866.7, tx_packets 70000, tx_retries 350, tx_failed 2, tx_duration_us 1520000, airtime_weight 256.
- `00:00:5e:00:53:03` (slow ESP32-like): signal −71, tx_bitrate 1.0, tx_retries 9100, tx_duration_us 48700000 → the **airtime hog** (≈ 97% of TX airtime between the two).

## synthetic_conntrack.txt → `parse_conntrack`
- 5 entries parsed. Flows kept for classification: the LAN-originated **TCP/UDP** ones only (ICMP and router-originated `10.0.2.1` ignored) → 4.
- Entry 1: `udp`, family 4, lan `10.0.1.2:51820` → remote `192.0.2.10:19305`, orig packets 1520 / bytes 304000, reply packets 1490 / bytes 1490000, mark 174 (= 0xae = EF | 0x80). RuleClassifier → **voice** (port 19305 in Meet range).
- Entry 2: `tcp` 443, reply bytes 145000000, mark 136 (= 0x88 = CS1 | 0x80).
- Entry 3: IPv6 `fd00:1::2:40000 → fd00:3::2:3074`, family 6.

## sample_decisions.jsonl
- 10 events, types in order: start, sample, classify, verdict, action, rate, verify, intent, action, safe_mode.
