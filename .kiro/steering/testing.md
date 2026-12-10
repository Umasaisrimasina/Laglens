---
inclusion: always
---
# Testing policy: basic, important tests only

- For each module write **only the important tests**:
  - the main success path;
  - one or two failure paths;
  - the brief-critical rules: no starvation, rollback, safe mode, IPv6 twin, abstain, input validation.
- **No** exhaustive edge-case suites, snapshot tests or mocking frameworks. Target: 3–8 tests per module.
- Use `fixtures/` for tool outputs and `Shell(dry_run=True)` for commands. Tests must pass on macOS **without root**. Linux/root integration tests are skipped elsewhere.
- Run with `python -m unittest discover -s tests -q` (or `scripts/test.sh`).
- **Review rule:**
  - if all tests pass, **don't spend time reviewing**; move on;
  - **only when a test fails**: read the failure, find the root cause, fix the code (not the test, unless the test is wrong per `docs/02`), and re-run.
  - After 2 failed fix attempts, stop and write the issue in `HANDOFF.md`, or switch to the strongest model (see `workflow.md`).
- Integration (Linux VM / PC) checks live in `lab/` and `scenarios/` and are run by hand on Linux.
