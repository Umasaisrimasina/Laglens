# 01 Foundation: requirements

**Goal:** the reusable base that every other spec imports: contracts, config, the command runner, input validation, the decision log, pure metrics and command builders, and the test runner.

1. THE SYSTEM SHALL define every shared type exactly as in `docs/02_MODULES_AND_INTERFACES.md` §2, in `laglens/core/contracts.py`.
2. WHEN a config JSON is loaded THE SYSTEM SHALL validate required keys and types, fill defaults, ignore keys starting with `_`, and warn on other unknown keys (`docs/02` §3).
3. WHEN a command runs THE SYSTEM SHALL use an argv list (never `shell=True`), with a 10 s timeout, optional netns and optional SSH prefix, record it in `history`, and in dry-run mode execute nothing that changes state (reads still execute).
4. WHEN any value from config, API or parsed output is put into a command THE SYSTEM SHALL validate it (IP, MAC, interface name, class, minutes) and reject invalid input with a clear error.
5. THE SYSTEM SHALL append decision-log events as JSON lines (`docs/02` §4), keep the last 500 in memory, rotate the file at 50 MB, and never crash the loop on disk errors.
6. THE SYSTEM SHALL provide pure metric functions: percentile, added latency, jitter, loss %, Jain index, settle time, RPM, mean absolute % error (`docs/04` §6).
7. THE SYSTEM SHALL provide pure command builders for every recipe in `docs/02` §6, each returning `(commands, undo_commands)`.
8. THE SYSTEM SHALL offer one test command (`scripts/test.sh`) that runs all unit tests on macOS without root.
