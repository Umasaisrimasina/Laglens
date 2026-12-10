# 02 Sense: tasks (depends on 01)

Wave A (parallel): 1, 2, 3, 4, 5. Wave B: 6. Wave C: 7.

- [ ] 1. `parsers/tc.py` + tests on `fixtures/synthetic_tc_cake_ifb.json` (and `real_tc_*` if present). _Req 1_
- [ ] 2. `parsers/ping.py` + tests (21.4 / None). _Req 2_
- [ ] 3. `parsers/iw.py` + tests (2 stations; ESP32 = airtime hog ≈ 97%). _Req 3_
- [ ] 4. `parsers/conntrack.py` + tests (5 parsed, 4 LAN TCP/UDP flows, IPv6 entry, marks 174/136). _Req 4_
- [ ] 5. `parsers/iperf3.py`, `parsers/irtt.py` + tests with tiny hand-made JSON samples. _Req 5_
- [ ] 6. [hard] `sense/collector.py` with an injectable shell (a fake returning fixture text) + tests: rates from two consecutive fake samples, loss window, source failure → None + one error event. _Req 6, 7, 8_
- [ ] 7. Linux-only smoke test (skipped on macOS): `Collector(...).sample()` inside the lab namespace returns non-empty WAN stats. _Req 6_
