# LagLens build kit: start here

Team Freaks · TELIPORT Season 4 · Case Study 3 (MCV).
**Round 2 deadline: recorded as Sun 13 Dec 2026, 23:59 IST, UNVERIFIED (confirm on the portal).** Internal targets (IST): test day Sat 12 Dec 10:00–15:00 (tentative), code freeze Sat 12 Dec 18:00, submit by Sun 13 Dec 18:00.
**Deliverables:** 10-slide PPT + 3-minute video + prototype/repo.

## Who does what
- **Uma Sai Sri Masina builds everything**, using **Kiro on the MacBook M5**, and designs the slides by hand in the template (D9).
- **Movva Chenna Kesav joins for testing** (brings the Galaxy Book and Vivobook to Uma's home, runs the client devices on test day) and co-narrates the video (D11).
- The gateway is an **Ubuntu VM on the PC's Windows** (D14). The test-device kit is in `docs/12_TEST_DEVICE_KIT.md`.

## Start in 5 steps
1. Clone the repo on the Mac, then in Kiro: **File → Open Folder → `laglens-build/`**.
2. Kiro loads the rules automatically from `.kiro/steering/`:
   - product, tech, structure, testing, security, workflow;
   - UI style (loaded only when UI files are open).
3. Read `DECISIONS.md`. The Decision column is final and overrides the recommendations; some decisions are conditional with checkpoints (`docs/03` "Conditional checkpoints").
4. Follow `docs/03_BUILD_PLAN.md`, phase by phase. Each phase says which **spec** to run (`.kiro/specs/<NN-name>/tasks.md`).
5. For each task, open a **fresh chat** with `prompts/NEW_TASK.md`, or use Kiro's task buttons. At the end of each task, tick it in `STATUS.md`. Kiro keeps `INDEX.md` and `HANDOFF.md` up to date.

## Key files
| File | Purpose |
|---|---|
| `INDEX.md` | Where everything is, so Kiro reads one file instead of searching (saves credits) |
| `STATUS.md` | Checklist of phases, specs and tasks; current blockers |
| `DECISIONS.md` | Uma's final decisions D1–D17 (authoritative), execution notes, open items |
| `HANDOFF.md` | Short notes from the last chat/session for the next one |
| `phases/` | Step-by-step runbooks P0 to P8 (`phases/README.md`) |
| `docs/03_BUILD_PLAN.md` | Phases, AI-time schedule, what runs in parallel |
| `docs/11_KIRO_WORKFLOW.md` | Models (Auto vs manual), sub-agents and memory, context clearing, credits |
| `.kiro/specs/01…08` | Requirements → design → tasks for each reusable component group |

## Non-negotiables (brief)
- No decryption.
- Linux tc/CAKE.
- IPv4 + IPv6.
- Rollback + no starvation.
- Classifier confidence + correction.
- AI vs a deterministic baseline.
- Reproducible scripts and impairment settings.
- Emulation labelled.
- No secrets in git.
- Bounded, observable, reversible automation with a safe state.

**No number goes on a slide unless we measured it.** Real-world results are labelled REAL HOME and kept apart from EMULATED ones. Mobile data: 2 GB per SIM per test day (D17).
