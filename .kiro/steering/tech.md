---
inclusion: always
---
# Tech stack and environments

- **Language:** Python ≥ 3.10.
  - The **core daemon uses the standard library only**.
  - Extras are allowed only in `ml/` and `analysis/`: `lightgbm`, `scikit-learn`, `numpy`, `pandas`, `matplotlib`.
- **Enforcement tools:** `tc` (iproute2, CAKE, IFB, ctinfo, mirred), `nft`, `conntrack`, `iw`, `ip`. Measurement: `ping`, `irtt` (if installed), `iperf3`.
- **UI:** stdlib `http.server` + one static `index.html` + `style.css` + vanilla JS with `<canvas>` charts. **No CDN, no frameworks.**
- **Configs:** JSON (no YAML dependency). Scenario definitions are JSON too.

## Environments (where code runs)

| Env | Machine | Can run |
|---|---|---|
| macOS | MacBook M5 (Kiro) | Writing code; unit tests that need no root/Linux (parsers, brain, policy, UI replay) |
| Linux VM | UTM Ubuntu 24.04 ARM64 on the Mac | Lab (network namespaces), CAKE, nft, integration tests, as root |
| PC | i7-8700, Ubuntu 24.04 (dual boot) | The real LagLens gateway, real-home tests, full experiment matrix |

- Code moves between them **only through git** (commit, push, then `git pull`).
- Never assume Linux tools exist on macOS. Guard Linux-only tests with `@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() == 0, ...)`.
- Every system command goes through `laglens/core/shell.py` (argv lists, never `shell=True`, timeout, dry-run, history).
