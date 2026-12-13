# SETUP: run LagLens

Short guide. Full detail and the hardware plan are in `docs/01_SETUP_PC_AND_HARDWARE.md`. Anything not run by us is marked UNVERIFIED.

## What this setup covers
- The EMULATED lab: Linux network namespaces on one machine (a UTM Ubuntu VM on a MacBook). All published results come from here (100/20 Mbps line, base RTT 10 ms).
- No real-home run exists. The real-home plan is `docs/14_REAL_HOME_TEST_PLAN.md` (not executed).

## Prerequisites
| Item | Version we used | Status |
|---|---|---|
| Ubuntu VM | Kernel 7.0.0-48-generic (from `results_n3/20261212/REPORT.md`) | verified in run reports |
| Python 3 | stdlib only for the daemon. The VM Python version is not recorded in the reports | UNVERIFIED |
| iproute2 (`tc`), nftables, conntrack, iw, iperf3, iputils-ping, irtt | installed via apt; exact versions are written to each run's `manifest.txt` | see `manifest.txt` per run |
| ML and analysis extras | `lightgbm`, `scikit-learn`, `numpy`, `pandas`, `matplotlib` (`requirements-ml.txt`, unpinned) | exact versions UNVERIFIED |

## Install (VM)
```bash
sudo apt install -y git python3 python3-venv python3-pip iproute2 iperf3 iputils-ping \
  nftables conntrack tcpdump iw dnsmasq ethtool jq curl irtt
git clone https://github.com/Umasaisrimasina/Laglens && cd Laglens
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-ml.txt        # ML/analysis only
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
- Scenarios S3 to S5, F and S1v6 are defined but have no results.
