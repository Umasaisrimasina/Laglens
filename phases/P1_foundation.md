# P1 · Foundation: spec 01 (Wed 10 Dec, night, ~1 h AI)

**Goal:** the reusable base every other module imports.

## Ready first
- P0 R0.1 done. The VM/PC aren't needed yet.

## Requirements (spec `01-foundation/requirements.md` 1–8)
- R1.1 `laglens/core/contracts.py` = `docs/02` §2 exactly. (Req 1)
- R1.2 `config.load` validates `configs/lab.json` and `configs/home_pc.json`; clear errors; `_comment` ignored. (Req 2)
- R1.3 `Shell`: argv only, timeout, netns/ssh prefix, dry-run records and doesn't execute. (Req 3)
- R1.4 `validate.py` rejects injection strings. (Req 4)
- R1.5 The decision log round-trips `fixtures/sample_decisions.jsonl`, rotates, and doesn't crash on disk errors. (Req 5)
- R1.6 `metrics/stats.py`: correct hand-computed values. (Req 6)
- R1.7 `net/commands.py`: every recipe in `docs/02` §6 with undo, golden-tested. (Req 7) **[hard]**
- R1.8 `scripts/test.sh` is green on macOS without root. (Req 8)

## Steps
1. New Kiro chat → the prompt below.
2. Kiro runs **Wave A** (tasks 1–4) as parallel sub-agents (check memory: `docs/11` §3), then **Wave B** (5–7), then **Wave C** (8).
3. A test fails → `prompts/FIX_FAILING_TEST.md`. Task 8 fails twice → switch to the strongest model for that task only.
4. **Meanwhile, on the PC (human/machine):**
   - lab baseline 5 × none + 5 × cake (`docs/01` §4) → `results/lab-baseline/`;
   - capture `fixtures/real_*`;
   - commit from the PC; `git pull` on the Mac.

## Kiro prompt
```
Phase P1. Read INDEX.md, HANDOFF.md (top), .kiro/specs/01-foundation/{requirements,design,tasks}.md
and docs/02 §2, §3, §4, §6. Check memory pressure (memory_pressure | tail -1) and propose how many
Wave A tasks to run in parallel per .kiro/steering/workflow.md. After my "go", run the waves with one
sub-agent per task, basic tests only, review only on failure. Commit after each task and update
tasks.md, STATUS.md, INDEX.md and HANDOFF.md.
```

## Exit checklist
- [ ] R1.1–R1.8
- [ ] PC baseline + real fixtures committed
- [ ] tag `p1-done`
