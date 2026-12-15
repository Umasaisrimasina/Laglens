# SETUP: run LagLens

This guide covers the EMULATED lab and the tested REAL HOME gateway setup. Detailed hardware and network checks are in [`docs/01_SETUP_PC_AND_HARDWARE.md`](docs/01_SETUP_PC_AND_HARDWARE.md). Items that were not verified on the relevant hardware are marked **UNVERIFIED**.

## Evidence scope

- **EMULATED:** Linux network namespaces in an Ubuntu VM, with a 100/20 Mbps shaped line and 10 ms base RTT. The committed reports under `results_n3/`, `results_s2ts/`, `results_s3/`, `results_f/`, `results_s1v6/`, and `results/ml/` contain the measurements and sample sizes.
- **REAL HOME:** **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).** The actual measurements are recorded in [`REAL_HOME_RESULTS.md`](REAL_HOME_RESULTS.md). The earlier attempt with 0.0 Mbps goodput had a failed load capture and is superseded.

## Recorded prerequisites

| Item | Recorded version or environment | Source |
|---|---|---|
| Host | MacBook Air M5, UTM virtual machine | `docs/14_REAL_HOME_TEST_PLAN.md` |
| Ubuntu VM | Ubuntu 26.04, kernel 7.0.0-48-generic | committed run manifests |
| Python, daemon and lab | 3.14.4; core code uses the standard library | committed run manifests |
| Python for ML | 3.12.16 in `.venv-ml` | [`EVIDENCE_VERIFICATION.md`](EVIDENCE_VERIFICATION.md#ml-environment-record) |
| LightGBM, scikit-learn | 4.7.0, 1.10.0 | [`EVIDENCE_VERIFICATION.md`](EVIDENCE_VERIFICATION.md#ml-environment-record) |
| numpy, pandas, matplotlib | versions not recorded | **UNVERIFIED** |
| iproute2 | 6.19.0, libbpf 1.6.3 | `results_s2ts` manifests |
| nftables | 1.1.6 | committed run records |
| iperf3 | 3.20, cJSON 1.7.15 | committed run manifests |
| irtt | 0.9.1 | `results_s2ts` manifests |
| conntrack, iw, iputils-ping | installed from Ubuntu packages; versions not recorded | **UNVERIFIED** |

`results_n3` manifests report `tc` and `irtt` as not installed because those manifests predate the version-probe fix. Later `results_s2ts` manifests contain the recorded versions above.

## Install on Ubuntu

```bash
sudo apt install -y git python3 python3-venv python3-pip iproute2 iperf3 iputils-ping \
  nftables conntrack tcpdump iw dnsmasq ethtool jq curl irtt
git clone https://github.com/Umasaisrimasina/Laglens && cd Laglens
python3.12 -m venv .venv-ml
.venv-ml/bin/pip install -r requirements-ml.txt
```

The `.venv-ml` environment is only needed for ML and optional analysis. The daemon, lab summaries, tests, and deck builders use the Python standard library.

## Verify kernel support

```bash
sudo modprobe sch_cake sch_netem ifb act_ctinfo act_mirred nf_conntrack && echo MODULES_OK
sudo ip link add d0 type dummy && sudo ip link set d0 up
sudo tc qdisc add dev d0 root cake bandwidth 10mbit diffserv4 && echo CAKE_OK
sudo ip link del d0
```

Record versions with:

```bash
uname -r; tc -V; nft --version; iw --version; iperf3 --version | head -1; python3 --version
```

## Run tests, demo, experiments, and dashboard

```bash
scripts/test.sh
sudo ./lab/demo.sh
sudo ./lab/run_matrix.sh --scenarios S1,S2 --arms none,static,laglens --runs 3
python3 analysis/summarize_matrix.py results/<date>
python3 -m ml.evaluate
python3 -m laglens --replay fixtures/sample_decisions.jsonl
```

The dashboard is available at `http://127.0.0.1:8080`. It binds to localhost by default. A non-loopback bind requires the authenticated LAN configuration described in [`docs/09_SECURITY.md`](docs/09_SECURITY.md).

Reset only LagLens-created state with `deploy/reset.sh` or `python3 -m laglens --reset`.

## Emulation model and limitations

- The lab uses namespaces `cli`, `rtr`, `isp`, and `srv`. Netem and TBF model the ISP line and its oversized queue.
- VM scheduling noise affects all latency values. Added latency can be slightly negative because each run subtracts its idle median; the cause of the approximately -1 ms S1 value is **UNVERIFIED**.
- Classifier measurements use generated traffic, not real-device traffic.
- Wi-Fi airtime control requires supported hardware and is PARTIAL on the tested setup.
- S1, S2, and S3 have EMULATED N=3 results. F and S1v6 have EMULATED N=1 results. S4 and S5 have no measured results.
- The REAL HOME N=2 results are a separate dataset and must not be combined with EMULATED measurements.
