# P3 · Act and safety: spec 04 (Thu 11 Dec, morning, ~2 h AI + ~1 h VM)

**Goal:** LagLens changes the network safely, verifies, rolls back, and runs as a daemon. First real-kernel run in the VM.

## Ready first
- P2 done.
- The VM shows `MODULES_OK` / `CAKE_OK`.
- `git pull` done in the VM.

## Requirements (spec 04, Req 1–9)
- R3.1 The probe gives the right level for each fake capability set.
- R3.2 Enforcer: only builder commands; undo for every action; a failed apply → undo; ctinfo and nft fallbacks. **[hard]**
- R3.3 Policy: verdict × level mapping; one intervention per WAN; back-off after 3 rollbacks in 5 min; boosts ≤ 2, ≤ 60 min, auto-expiry. **[hard]**
- R3.4 Verifier: keep, rollback, ok_ms, bulk guard (no starvation), missing samples → rollback.
- R3.5 Daemon: a replayed fault produces verdict → action → verify(keep) → report in the log; Ctrl-C → `safe_mode`. **[hard]**
- R3.6 **VM:** the daemon runs in `ll-rtr` for 20 s without errors; `--reset` leaves no trace (`tc qdisc show`, `nft list ruleset`, `ip rule` unchanged from before).
- R3.7 `deploy/pc_gateway_setup.sh`, `reset.sh`, and a hardened `laglens.service` (`docs/09` §5).
- R3.8 VM smoke: S1 none vs laglens, 1 run each, produces `summary.json` (smoke only, not a result).

## Steps
1. New chat → prompt. Waves: A (probe, enforcer, verify) → B (policy, daemon) → C (VM smoke, deploy) → D (S1 smoke).
2. Tasks 6 and 8 are **manual in the VM**. Kiro writes the commands; you run them (`ssh` into the VM from the Mac terminal) and paste back the last 30 lines.
3. Real-kernel errors (tc/nft rejected) → switch to the strongest model, fix the builders, and update `docs/02` §6 in the same commit.

## Kiro prompt
```
Phase P3. Read INDEX.md, HANDOFF.md (top), .kiro/specs/04-act-safety/*, docs/02 §5.9–5.13 and §6,
docs/08_LLD.md §2–§5 and docs/09_SECURITY.md §3 (T2–T5, T9). Plan the waves. Tasks 6 and 8 need the
Linux VM: give me exact commands to run there and wait for my pasted output. Basic tests, review only
on failure, commit per task, update tasks/STATUS/INDEX/HANDOFF.
```

## Exit checklist
- [ ] R3.1–R3.8
- [ ] tag `p3-done`
