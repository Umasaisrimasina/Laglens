# 06 Experiments: tasks (depends on 04; parallel with 05 and 07)

Wave A (parallel): 1, 2, 7, 8. Wave B: 3, 4, 9. Wave C: 5, 6.

- [ ] 1. [hard] `scenarios/runner.py` + scenario JSON schema + unit test with a fake executor (step order, outputs written). _Req 1_
- [ ] 2. Extend `lab/testbed.sh`: `laglens` arm, `tv1–tv3`/`game` bridge, ☆ `autorate` arm, ☆ `isp2`. _Req 2_
- [ ] 3. `scenarios/S1.json, S2.json, S3.json, F.json` (+ S4 real, ☆ S5). _Req 3_
- [ ] 4. `lab/run_matrix.sh` (interleaved arms, N runs, manifest). _Req 4_
- [ ] 5. `lab/demo.sh` (reset → condition → collect → report). _Req 5_
- [ ] 6. `analysis/summarize_matrix.py` + `make_charts.py` + `anonymise.py` + tests on small fake result folders. _Req 6, 8_
- [ ] 7. `clients/` role scripts (sh + ps1) + `clients/README.md`. _Req 7_
- [ ] 8. `clients/esp32_slow_station/` sketch + README. _Req 7_
- [ ] 9. Linux VM: run S1 and S2 once per arm as a smoke test (not a result). _Req 1–4_
