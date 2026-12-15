# 13 · Risks and fallbacks

| # | Risk | Likelihood | Impact | Early sign | Fallback |
|---|---|---|---|---|---|
| R1 | Gateway VM cannot carry and shape real client traffic | M | H | Verification gate G1–G7 fails | Keep the lab evidence labelled EMULATED. Reassess USB passthrough or bridged networking before changing the host installation. |
| R2 | `sch_cake` or `act_ctinfo` is missing | L–M | H | `modprobe` errors | Install the matching `linux-modules-extra` package. If unavailable, document the reduced ingress capability. |
| R3 | nftables syntax differs on the target system | M | M | `nft -f` rejects the ruleset | Use the fallback rules in `docs/02_MODULES_AND_INTERFACES.md` and disable unsupported path actions. |
| R4 | Compatible Wi-Fi airtime hardware is unavailable | M | M | `iw phy` lacks airtime controls | Run at PARTIAL level: locate and advise, without claiming airtime enforcement. |
| R5 | USB tethering interface is unstable | M | M | WAN disappears during a run | Use short runs, retry cleanly, or prefer the fixed line. |
| R6 | Mobile data approaches the 2 GB per-SIM daily limit | M | M | `data_usage.csv` exceeds 1.8 GB | Stop that SIM's runs and move remaining tests to the fixed line. |
| R7 | Module behavior diverges from the documented contracts | M | M | Integration tests fail | Treat `docs/02_MODULES_AND_INTERFACES.md` and tests as the interface contract; fix the implementation before collecting evidence. |
| R8 | Results show no improvement | L–M | H | A retained report shows no gain | Report the result honestly, retain the baseline comparison, and state the limitation. |
| R9 | VM timing noise hides small latency differences | M | M | High run-to-run spread | Interleave arms, report N and ranges, and avoid claims smaller than the observed noise. |
| R10 | Video exceeds submission limits | M | M | Duration or file size exceeds the stated limit | Use the shorter cut, H.264 at 1080p30 or 720p, and recheck duration and size. |
| R11 | Secrets or real identifiers enter public material | L | H | Privacy or secrets scan finds a real value | Remove the value, rotate any exposed credential, rerun scans, and keep the repository private until clean. |
| R12 | Real-home sample size is too small for broad claims | H | M | Only N=2 per arm is available | State N=2, keep REAL HOME separate from EMULATED evidence, and avoid population-level claims. |
