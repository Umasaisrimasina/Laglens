# SETUP: run LagLens

Short guide. Full detail and the hardware plan are in `docs/01_SETUP_PC_AND_HARDWARE.md`. Anything not run by us is marked UNVERIFIED.

## What this setup covers
- The EMULATED lab: Linux network namespaces on one machine (a UTM Ubuntu VM on a MacBook). All published results come from here (100/20 Mbps line, base RTT 10 ms).
- No real-home run exists. Real-home test next: `docs/14_REAL_HOME_TEST_PLAN.md` (not executed).

## Prerequisites
Versions are the ones recorded in `HANDOFF.md` and the run manifests (`results_s2ts/20261212/.../manifest.txt`, `results_n3/...`). Not recorded means UNVERIFIED.

| Item | Version we used | Source |
|---|---|---|
| Host | MacBook Air M5, UTM virtual machine | HANDOFF.md |
| Ubuntu VM | Ubuntu 26.04, kernel 7.0.0-48-generic | HANDOFF.md, manifests |
| Python (system, VM) | 3.14.4 (daemon, lab, analysis: stdlib only) | manifests |
| Python for ML | 3.12.16 in `.venv-ml` (made with uv, apt has no python3.12 on Ubuntu 26.04) | HANDOFF.md |
| LightGBM, scikit-learn | 4.7.0, 1.10.0 (as recorded in HANDOFF.md) | HANDOFF.md |
| numpy, pandas, matplotlib | versions not recorded (`requirements-ml.txt` is unpinned) | UNVERIFIED |
| iproute2 (`tc`) | `tc utility, iproute2-6.19.0, libbpf 1.6.3` | `results_s2ts` manifest |
| nftables | 1.1.6 | HANDOFF.md |
| iperf3 | 3.20 (cJSON 1.7.15) | manifests |
| irtt | 0.9.1 (apt) | `results_s2ts` manifest |
| conntrack, iw, iputils-ping | installed via apt, versions not recorded | UNVERIFIED |
| Tests | Mac: 483 OK, 17 skipped. VM: 481 or more OK | last test runs, 12 Dec |

Note: `results_n3` manifests show `version_tc` and `version_irtt` as "not installed" because they were written before the manifest fix. The versions above come from the later `results_s2ts` manifests.

## Install (VM)
```bash
sudo apt install -y git python3 python3-venv python3-pip iproute2 iperf3 iputils-ping \
  nftables conntrack tcpdump iw dnsmasq ethtool jq curl irtt
git clone https://github.com/Umasaisrimasina/Laglens && cd Laglens
python3.12 -m venv .venv-ml                # ML run used Python 3.12 (see table)
.venv-ml/bin/pip install -r requirements-ml.txt   # ML/analysis only
```

## Verify the kernel features (must print both)
```bash
sudo modprobe sch_cake sch_netem ifb act_ctinfo act_mirred nf_conntrack && echo MODULES_OK
sudo ip link add d0 type dummy && sudo ip link set d0 up
sudo tc qdisc add dev d0 root cake bandwidth 10mbit diffserv4 && echo CAKE_OK
sudo ip link del d0
```
Record versions: `uname -r; tc -V; nft --version; iw --version; iperf3 --version | head -1; python3 --version`.

## Run
```bash
scripts/test.sh                                   # unit tests (no root)
sudo ./lab/demo.sh                                # scripted demo: reset, condition, evidence, report
sudo ./lab/run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 3
python3 analysis/summarize_matrix.py results/<date>
python3 -m ml.evaluate                            # classifier report (results/ml/report.md)
```
Dashboard: `http://127.0.0.1:8080` (localhost by default; a token is required off localhost). Reset everything LagLens created: `deploy/reset.sh` or `python3 -m laglens --reset`.

## Emulation model and limits
- One host, namespaces `cli`, `rtr`, `isp`, `srv`. The ISP line is shaped with netem/tbf with an oversized buffer.
- The lab runs inside a VM, so VM timing noise applies to every latency number.
- Added latency = probe RTT under load minus the median idle RTT of the same run. This can be slightly negative (about -1.0 ms in S1); the cause is UNVERIFIED.
- Classifier results use generator traffic, not real-device traffic.
- Wi-Fi airtime control needs supported hardware and is PARTIAL here.
- S3 (N=3), F (N=1) and S1v6 (N=1) have EMULATED results; S4 and S5 are defined but have no results.
- Real-home test next: `docs/14_REAL_HOME_TEST_PLAN.md`.
