# 04 Act and safety (PROBE / ADAPT / DECIDE / VERIFY / LOOP): requirements

1. THE probe SHALL detect cake, ifb, act_ctinfo, nft, conntrack, airtime and AQL, and set the level FULL / PARTIAL / ADDON / DIAGNOSE (`docs/02` §5.9). `level_override` wins.
2. THE enforcer SHALL apply only commands from `laglens/net/commands.py`, fill `undo` for every action, and on any apply failure run that action's undo and raise.
3. THE enforcer SHALL fall back to ingress without DSCP restore if act_ctinfo is missing, and to the fallback nft rules if nft rejects the main syntax (`docs/02` §6).
4. THE policy SHALL map verdicts to actions per `docs/02` §5.11, respect the level, allow one intervention per WAN at a time, and back off 60 s after 3 rollbacks in 5 min, and SHALL NOT cut a line direction within `estimator.policy_settle_s` of an estimator cut on the same wan and direction (the suppression is logged as `suppressed`, creates no action).
5. WHEN a user boost is requested THE policy SHALL accept at most 2 active boosts, each ≤ 60 min, and expire them automatically.
6. THE verifier SHALL keep or roll back each action per `docs/02` §5.12, including the bulk-throughput guard (no starvation).
7. THE daemon SHALL run `INIT → PROBE → SETUP → RUN ⇄ SAFE → EXIT`. On 3 errors in 30 s, SIGINT or SIGTERM → safe mode. `--reset` removes every LagLens object.
8. THE CLI SHALL support `--config --dry-run --level --no-dashboard --once --seconds N --safe-mode --reset` (`docs/02` §5.13).
9. THE deploy scripts SHALL set up the PC's **Ubuntu VM** as a home gateway (Topology A; B only if verified, `docs/01` §5), reset it, and provide a hardened systemd unit (`docs/09_SECURITY.md` §5). They SHALL include the **VM network verification gate** (`docs/01` §1, G1–G7) as a script (`deploy/vm_gate.sh`) that prints PASS/FAIL per check and refuses to continue to real tests on a failure.
10. THE gateway setup SHALL add an nft input rule that allows the dashboard port from the LAN interface only (D13) and SHALL NOT touch other rules.
