# Start of a phase (paste into a NEW Kiro chat)

I'm Uma, building LagLens. We're starting **Phase <P#>** from `docs/03_BUILD_PLAN.md`.

1. Read `INDEX.md`, `STATUS.md`, the top entry of `HANDOFF.md`, and the Phase <P#> section of `docs/03_BUILD_PLAN.md`. Don't open other files unless these point to them.
2. Tell me in ≤ 5 lines:
   - which spec(s) this phase runs;
   - which tasks can run **in parallel** (waves in `tasks.md`);
   - which tasks are `[hard]`;
   - anything blocked (open `DECISIONS.md` rows, missing environment checks).
3. Check memory pressure (`memory_pressure | tail -1`) and propose how many tasks to run at once, per `.kiro/steering/workflow.md`.
4. Wait for my "go". Then run the wave(s), one sub-agent per task.
