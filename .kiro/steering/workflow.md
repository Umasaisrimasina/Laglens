---
inclusion: always
---
# How to work in this repo (Kiro): saving context and credits (full guide: `docs/11_KIRO_WORKFLOW.md`)

1. **Start every task by reading `INDEX.md`, `STATUS.md` and the top entry of `HANDOFF.md`.** Open only the files those point to. Don't scan the whole repo.
2. **One task = one fresh chat or sub-agent.** When a task is done:
   1. tick it in the spec's `tasks.md` and in `STATUS.md`;
   2. add 3–6 lines to `HANDOFF.md`;
   3. update `INDEX.md` if files changed;
   4. commit;
   5. **start a new chat for the next task** (clears context).
3. **Parallel work:** run independent tasks with sub-agents/"Run all tasks". Each `tasks.md` marks the dependency waves. Before launching more parallel work, check the Mac's memory pressure (`memory_pressure | tail -1` or Activity Monitor):
   - **green** → run the whole wave;
   - **yellow** → at most 2 at a time and pause the Linux VM if idle;
   - **red** → one at a time.
   - Sub-agents' thinking happens in the cloud. Local memory is used by Kiro, the VM, browsers and test processes.
4. **Models (D15):** use **Auto** by default. Switch to the strongest available model only when:
   - (a) a task is marked `[hard]`;
   - (b) Auto failed the same task twice;
   - (c) architecture, complex debugging, design or security review.
   Switch back to Auto afterwards.
5. **Commit after every finished task** (`git add -A && git commit -m "<spec>/<task>: …"`) and push at least every hour.
6. **Do the task in front of you.** No refactors, renames or "improvements" outside the task. If you notice something, add it to `STATUS.md` → "Noticed (later)".
7. **Never fabricate data or results.** Tests use fixtures; results come from real runs.
