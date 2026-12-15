# Fixtures

Inputs for unit tests that need no root.

- `synthetic_*`: hand-written by us in the **exact format** of the real tools (iproute2 `tc -s -j`, `iw station dump`, `conntrack -L -o extended`, `ping`). The addresses are documentation ranges (RFC 5737 / RFC 3849-style / RFC 7042 MACs), so nothing real.
- `real_*`: captured on the PC/VM using the procedure in `docs/01` §4. When a `real_*` file exists, tests must parse **both** it and the synthetic version.
- `sample_decisions.jsonl`: a full synthetic decision-log cycle (start → sample → classify → verdict → action → rate → verify + Lag Report → intent → boost → safe_mode). Used for the dashboard replay mode and log tests. **Synthetic, never a result.**

Expected values to assert: `EXPECTED.md`.
