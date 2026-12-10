# 11 · Kiro workflow: models, sub-agents, memory, context, credits

## 1. Setup (once, about 10 min)
1. Install Kiro on the Mac and sign in. Credits: about **9,000**.
2. `git clone <repo>`. In Kiro: **Open Folder → `laglens-build/`**.
3. Check that **Steering** shows: `product`, `tech`, `structure`, `testing`, `security`, `workflow` (always), and `ui-style` (only when UI files are open).
4. Check that **Specs** shows `01-foundation … 08-deliverables`. Each has Requirements / Design / Tasks.
5. In a terminal: `python3 --version` (≥ 3.10). Then `python3 -m venv .venv` and use it as Kiro's interpreter.
   - **Python versions:** the Mac venv is Python 3.15. LightGBM/scikit-learn wheels may lack 3.15, so ML training and recording run in the Ubuntu VM (Python 3.12).

## 2. Models: Auto vs manual
- **Default: Auto** (1.0× credits; Kiro picks the model per request).
- **Decision D15:** Auto by default; the strongest available model for `[hard]` tasks, architecture, complex debugging, security reviews, or after Auto fails twice on the same task.
- **Switch to the strongest model** (Opus-class) only when:
  - (a) the task is tagged `[hard]` in `tasks.md` **and** Auto's first attempt fails its tests;
  - (b) Auto failed the same task twice (`prompts/FIX_FAILING_TEST.md`);
  - (c) architecture, design or security review: P3 enforcer/policy/daemon, the VM network gate design (D14), the LAN-auth dashboard (D13), P7 final review;
  - (d) debugging real-kernel failures (tc/nft errors from the VM or PC).
- **Switch back to Auto** right after.
- With ~9,000 credits there's room to be generous. Don't use the strongest model for routine tasks anyway: it costs about 2× and is slower.

| Task type | Model |
|---|---|
| Parsers, metrics, configs, scripts, UI, docs, tests | Auto |
| `[hard]` tasks: command builders, collector, estimator, enforcer, policy, daemon, scenario runner | Auto first → strongest if tests fail |
| Kernel/nft/tc debugging from real output | Strongest |
| Final review of the security doc + safety code | Strongest (one pass) |

## 3. Sub-agents and parallel work (decide by memory, not a fixed number)
- Each `tasks.md` lists **waves**. Tasks in the same wave are independent and can run as parallel sub-agents (or with Kiro's "Run all tasks"). Separate specs in one phase (P2: 02 + 03; P4: 05 + 06 + 07) can also run side by side.
- Sub-agents do their thinking in the cloud. Local memory is used by Kiro itself, the UTM VM (give it **4 GB**), browsers and test processes.
- **Before each wave**, check memory pressure:
  ```bash
  memory_pressure | tail -1        # "System-wide memory free percentage: NN%"
  ```

  | Free % | Pressure | How many tasks at once |
  |---|---|---|
  | > 40% | green | **whole wave** (all independent tasks) |
  | 20–40% | yellow | **2 at a time**; pause the VM if it's idle; close browser tabs |
  | < 20% | red | **1 at a time**; stop the VM; restart Kiro if it's above 4 GB |

- Re-check after each wave and adjust. Don't fix a number in advance.
- **Conflicts:** tasks in one wave never write the same file (the waves were designed that way). If two must touch `INDEX.md`/`STATUS.md`, each sub-agent appends its lines at the end; the last one to finish tidies up.

## 4. Context: keep it small (saves credits and avoids mistakes)
1. **New chat per task.** Close the chat once the task is committed.
2. Every chat starts from `INDEX.md` → the top `HANDOFF.md` entry → the spec files. **No repo-wide searches** unless INDEX has no answer; if that happens, add the missing pointer to INDEX.
3. Use Kiro's `#File` / `#Folder` context only for the files the task names.
4. When a chat gets long (Kiro auto-summarises near 80%), ask it to write a HANDOFF checkpoint, then **start a new chat**.
5. Paste only the **failing part** of logs (the last 30 lines), not whole outputs.

## 5. Credits
- Note the usage at each phase end in `STATUS.md` ("Credits used / left").
- Expected (rough): P1 ~5–8%, P2 ~10–15%, P3 ~15%, P4 ~20–25%, P7 ~5–10% of the budget. Fixes and reruns use the rest.
- If credits drop below 25% before P5, cut ☆ items (`docs/03` cut order).

## 6. Git rhythm
- Commit after every task. Push at least hourly and at every phase end. Tag `p1-done`, `p2-done`, …
- The PC and the VM get code **only via `git pull`**.
- Before a push, run the checks in `docs/09` §7.

## 7. When Kiro needs Linux/root
Kiro runs on macOS. For VM/PC steps, Kiro writes the exact commands into the chat (or a script under `lab/`). Uma runs them in the VM/PC terminal and pastes back the **last 30 lines** of output.
