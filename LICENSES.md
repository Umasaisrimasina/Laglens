# LICENSES: third-party tools

LagLens runs these tools as separate processes or imports them for ML and analysis only. The core daemon uses the Python standard library only. Licences below come from `docs/reference/open_source_tools.md` (survey of 29 Oct 2026, read from the projects' repositories where tagged [V]) or general knowledge. We could not re-check anything offline, so every row is UNVERIFIED against the version we installed. Check `manifest.txt` in a run folder for installed versions.

| Tool | Use in LagLens | Licence | Source of the licence info |
|---|---|---|---|
| Linux kernel (tc, CAKE, netem, IFB, netfilter) | Queueing, shaping, marks | GPL-2.0 | open_source_tools.md, section 5 |
| nftables | DSCP and ct marks | GPL-2.0 | general knowledge, UNVERIFIED |
| iproute2 (`tc`, `ip`) | Qdisc and namespace setup | GPL-2.0 | general knowledge, UNVERIFIED |
| iperf3 | Bulk download load | BSD-3 | open_source_tools.md [V] |
| irtt | Call-like probe | GPL-2.0 | open_source_tools.md [V] |
| iputils ping | Probe (ping -D timestamps) | BSD-3 and GPL-2.0 parts, UNVERIFIED | general knowledge, UNVERIFIED |
| iw, conntrack-tools, ethtool | Wi-Fi station data, flow counters | iw ISC (UNVERIFIED), conntrack-tools GPL-2.0, ethtool GPL-2.0 | open_source_tools.md section 6 says upstream iw licence not verified |
| cake-autorate | Named as the comparison baseline; NOT run, no code used | GPL-2.0 | open_source_tools.md [V] |
| LightGBM | Classifier | MIT | general knowledge, UNVERIFIED |
| scikit-learn | Metrics, split helpers | BSD-3 | general knowledge, UNVERIFIED |
| NumPy, pandas, matplotlib | Analysis and charts | BSD-3 style (matplotlib: PSF-based) | general knowledge, UNVERIFIED |
| Python | Daemon and tools | PSF | general knowledge, UNVERIFIED |

## Notes
- No code was copied from tools without a licence file (see the "No licence file" row in `docs/reference/open_source_tools.md` section 5). Those projects are cited as ideas only.
- GPL tools are run as separate processes; none is linked into LagLens.
- LagLens's own licence: not decided yet (UNVERIFIED, add a `LICENSE` file before the repo is made public, decision D12).
- The slide deck cites two papers: arXiv:2311.05499 and arXiv:2603.16119 (BLADE, NSDI 2026). They are cited, not reused.
