# 01 Foundation: tasks

Wave A (parallel): 1, 2, 3, 4. Wave B (after A): 5, 6, 7. Wave C: 8.

- [ ] 1. Create the package layout from `.kiro/steering/structure.md` (empty `__init__.py` files), `scripts/test.sh`, `requirements-ml.txt` (ml/analysis extras only)
  - _Requirements: 8_
- [ ] 2. `laglens/core/contracts.py` copied from `docs/02` §2 + a test that builds one of each dataclass
  - _Requirements: 1_
- [ ] 3. `laglens/core/validate.py` + tests (valid/invalid IP v4/v6, MAC, iface, cls, minutes; injection strings like `"eth0; rm -rf /"` rejected)
  - _Requirements: 4_
- [ ] 4. `laglens/metrics/stats.py` + tests with hand-computed values (Jain of [1,1,1] = 1.0; [1,0,0] = 0.333; settle-time example)
  - _Requirements: 6_
- [ ] 5. `laglens/core/shell.py` + tests (dry-run records and doesn't execute; timeout; netns/ssh prefixes; argv only)
  - _Requirements: 3_
- [ ] 6. `laglens/core/config.py` + tests (`configs/lab.json` and `configs/home_pc.json` load; a missing key gives a clear error; `_comment` ignored)
  - _Requirements: 2_
- [ ] 7. `laglens/core/decisionlog.py` + tests (round-trip `fixtures/sample_decisions.jsonl`; rotation; disk error doesn't raise)
  - _Requirements: 5_
- [ ] 8. [hard] `laglens/net/commands.py` + golden tests comparing the outputs to the recipes in `docs/02` §6 (CAKE setup with/without ctinfo, nft script with v4+v6 twins, add/del element, path, airtime, safe mode, reset)
  - _Requirements: 7_
