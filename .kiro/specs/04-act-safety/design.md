# 04 Act and safety: design

- `act/probe.py`: `probe(cfg, shell) -> Capabilities`.
- `act/enforcer.py`:
  - `Enforcer(cfg, shell, log)` with `setup()`, `set_rate(wan, dir, kbit)`, `mark_flows(flows)`, `apply(action)`, `undo(action)`, `safe_mode()`, `reset()`;
  - tracks applied objects so reset only removes ours.
- `act/policy.py`: `Policy(cfg, caps)`, `.intervene(verdict, sample, rates) -> list[Action]`, `.boost(ip, minutes)`, `.cancel(id)`, `.expire(now)`. IDs `a<N>`.
- `act/verify.py`: `Verifier(cfg)`, `.start(action, before_ms, bulk_before)`, `.tick(sample, metric_fn) -> list[VerifyResult]`.
- `daemon.py`: the loop (`docs/08_LLD.md` §2 sequence), a shared `State` object for the UI (thread-safe snapshot dict).
- `__main__.py`: argparse.
- `deploy/pc_gateway_setup.sh` (args: WAN_IF, LAN_IF, LAN_IP/CIDR, DHCP range; dnsmasq; forwarding; `table ip laglens_nat` masquerade), `deploy/reset.sh`, `deploy/laglens.service`.
- Lab integration happens in spec 06 (runner) but is first smoke-tested here in the UTM VM.
