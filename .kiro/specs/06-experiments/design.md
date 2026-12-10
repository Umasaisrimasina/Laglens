# 06 Experiments: design

- `scenarios/runner.py`: `run(scenario_json, env: "lab"|"home", arm, run_k, outdir, seed)`. Steps map to small functions; lab uses `ip netns exec`, home uses SSH/manual prompts for client roles. Shared metric code from `laglens/metrics/stats.py`.
- `scenarios/S1.json … S5.json, F.json`: the parameters from `docs/04` §3 (rates, delays, durations, load commands, inject times).
- `lab/testbed.sh`: extend (keep the existing modes) with `laglens` and `autorate` arms, a `clients` bridge for S3, and `isp2` for S5.
- `lab/run_matrix.sh` → loops calling the runner; `lab/demo.sh`.
- `analysis/summarize_matrix.py` (stdlib + optional pandas), `analysis/make_charts.py` (matplotlib, black/grey).
- `analysis/anonymise.py` (IP/MAC → role names from the config).
- `clients/`:
  - `role_call.(sh|ps1)` (irtt or ping 20 ms → file);
  - `role_download.(sh|ps1)` (iperf3 -R);
  - `role_video.(sh|ps1)` (chunked downloads);
  - `role_game.(sh|ps1)` (small UDP);
  - `README.md`.
  - Windows uses PowerShell and the official iperf3/irtt binaries.
- ESP32: `clients/esp32_slow_station/` sketch (Arduino): join the 2.4 GHz SSID, force 802.11b, continuous TCP download from the PC.
