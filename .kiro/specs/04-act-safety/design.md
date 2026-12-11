# 04 Act and safety: design

- `act/probe.py`: `probe(cfg, shell) -> Capabilities`.
- `act/enforcer.py`:
  - `Enforcer(cfg, shell, log)` with `setup()`, `set_rate(wan, dir, kbit)`, `mark_flows(flows)`, `apply(action)`, `undo(action)`, `safe_mode()`, `reset()`;
  - tracks applied objects so reset only removes ours.
- `act/policy.py`: `Policy(cfg, caps)`, `.intervene(verdict, sample, rates, est_cuts=None, settle_s=0.0) -> list[Action]`, `.drain_suppressed()`, `.boost(ip, minutes)`, `.cancel(id)`, `.expire(now)`. IDs `a<N>`.
- `act/verify.py`: `Verifier(cfg)`, `.start(action, before_ms, bulk_before)`, `.tick(sample, metric_fn) -> list[VerifyResult]`.
- `daemon.py`: the loop (`docs/08_LLD.md` §2 sequence), a shared `State` object for the UI (thread-safe snapshot dict).
- `__main__.py`: argparse.
- `deploy/pc_gateway_setup.sh` (args: WAN_IF, LAN_IF, LAN_IP/CIDR, DHCP range; dnsmasq; forwarding; `table ip laglens_nat` masquerade; dashboard port allowed from LAN_IF only), `deploy/reset.sh`, `deploy/laglens.service`.
- `deploy/vm_gate.sh`: G1–G7 of `docs/01` §1 (NICs present, tether interface up, forwarding, CAKE/IFB applicable, client traffic crosses the VM, shaping bites, reset clean). Needs a live client for G5/G6, so it prompts and records the result in `results/<date>/vm_gate.txt` for `HANDOFF.md`. This replaces the dual-boot assumption (D14).
- Lab integration happens in spec 06 (runner) but is first smoke-tested here in the UTM VM and in the PC's Ubuntu VM.
