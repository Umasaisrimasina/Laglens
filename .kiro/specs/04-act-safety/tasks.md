# 04 Act and safety: tasks (depends on 01, 02, 03)

Wave A (parallel): 1, 2, 4. Wave B: 3, 5. Wave C: 6, 7. Wave D: 8.

- [x] 1. `act/probe.py` + tests with fake command outputs for each level. _Req 1_
- [x] 2. [hard] `act/enforcer.py` + dry-run golden tests (setup, rate, mark v4+v6, apply/undo each kind, failure → undo, ctinfo fallback, safe mode, reset touches only our objects). _Req 2, 3_
- [x] 3. [hard] `act/policy.py` + table-driven tests (verdict × level; one per WAN; back-off; boost limits/TTL/expiry). _Req 4, 5_
- [x] 4. `act/verify.py` + tests (keep, rollback, ok_ms, bulk guard, missing samples → extend once then rollback). _Req 6_
- [x] 5. [hard] `daemon.py` + `__main__.py` + tests with a fake collector replaying a scripted fault: the log shows verdict → action → verify(keep) → report; Ctrl-C → safe_mode event. _Req 7, 8_
- [x] 6. Linux VM smoke (manual, root): `lab/testbed.sh up`, run the daemon in `ll-rtr` for 20 s, inspect tc/nft, `--reset` leaves no trace. Fix recipes and update `docs/02` §6 if the kernel rejects anything. _Req 2, 3, 7_
- [x] 7. `deploy/pc_gateway_setup.sh` (VM gateway, LAN-only dashboard firewall rule), `deploy/reset.sh`, `deploy/laglens.service` (hardened), `deploy/vm_gate.sh` (G1–G7). _Req 9, 10_
- [ ] 8. Run `deploy/vm_gate.sh` on the PC's Ubuntu VM with a real client and record the result in `HANDOFF.md`; if a gate fails, stop and report the blocker to Uma (D14). _Req 9_ DEFERRED to P5 (mandatory hardware, PC Ubuntu VM + real client)
- [x] 9. Linux-only test: lab S1 quick run (none vs laglens, 1 run each) produces `results/…/summary.json` (used as a smoke check, not as a result). _Req 7_
