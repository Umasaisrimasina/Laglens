# 06 Experiments, demo, clients and analysis: requirements

1. ONE scenario runner SHALL execute JSON scenario definitions (steps: reset, set_arm, idle_probe, start_load, inject, probe, stop, collect, summarize) for both lab (netns) and real home (config + client roles).
2. THE lab testbed SHALL gain the arms `laglens` and (☆) `autorate`, extra client namespaces `tv1–tv3` and `game` on a LAN bridge (S3), and (☆) a second ISP namespace (S5).
3. THE system SHALL provide scenarios S1, S2, S3, S4 (real only), S5 (☆) and the locator fault bench F (`docs/04` §3) with ground-truth timestamps.
4. `lab/run_matrix.sh` SHALL run scenarios × arms × N runs, interleaved, writing `docs/02` §9 outputs with a manifest (kernel, versions, impairments, seed, label).
5. `lab/demo.sh` SHALL reset → introduce the condition → collect evidence → generate a short report, with the dashboard open (brief deliverable).
6. `analysis/summarize_matrix.py` SHALL produce `results/<date>/REPORT.md` with the tables in `docs/04` §7 (median [min–max], N, labels), including CPU and "results that don't favour us"; `analysis/make_charts.py` SHALL make PNG charts in the UI style (black/grey).
7. A client kit (`clients/`) SHALL let the Windows laptops, Mac and phones play roles (call probe, download, video, game) with one command per role (`docs/12_TEST_DEVICE_KIT.md`).
8. Results SHALL anonymise IPs/MACs to role names before commit.
