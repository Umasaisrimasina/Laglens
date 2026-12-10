# One task (paste into a NEW Kiro chat, or use Kiro's "Start task" button)

Task: **<spec>/<task number>: <title>** from `.kiro/specs/<spec>/tasks.md`.

- Read only:
  - `INDEX.md`;
  - the top entry of `HANDOFF.md`;
  - this spec's `requirements.md` and `design.md`;
  - the `docs/02` sections the design names.
- Implement the task exactly as specified. Reuse `laglens/core`, `laglens/metrics`, `laglens/net` and `laglens/parsers`; don't duplicate them.
- Write the **basic important tests** only (`.kiro/steering/testing.md`) and run `scripts/test.sh`.
  - All green → don't review, finish.
  - A failure → use `prompts/FIX_FAILING_TEST.md`.
- Finish:
  1. tick the task in `tasks.md` and `STATUS.md`;
  2. update `INDEX.md` (planned → done, new files);
  3. add a 3–6 line `HANDOFF.md` entry;
  4. `git add -A && git commit -m "<spec>/<n>: <title>"`.
- Then tell me "done, start a new chat for the next task".
