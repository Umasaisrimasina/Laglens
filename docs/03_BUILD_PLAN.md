# 03 · Build plan: Uma builds with Kiro; Kesav joins on test day

## How the time works
- **AI time:** Kiro writes code. A spec with 5–9 tasks takes roughly **45 min – 2.5 h**, faster when its waves run in parallel.
- **Human/machine time:** installs, cabling, test runs and recording. These can't be sped up.
- **Overlap them.** While Kiro runs a spec on the Mac, Uma does the human tasks (PC install, VM, cabling, borrowing devices). The schedule below is built that way.
- **Parallel inside a phase:** each `tasks.md` lists waves. Run a whole wave with sub-agents. The size is decided by memory pressure (`docs/11` §3), not a fixed number.
- **Rules for every task:** `.kiro/steering/workflow.md`:
  - fresh chat per task;
  - read `INDEX.md` first;
  - commit after every task;
  - basic tests only;
  - review only on failure.

Step-by-step runbooks: phases/P0…P8

## Schedule (IST, December 2026: Thu 10, Fri 11, Sat 12, Sun 13)

The calendar is tight. P0 starts tonight (Thu 10 Dec). The official submission deadline is **UNVERIFIED** (see "Deadlines" below); the code freeze and decide-by times are internal checkpoints.

| Phase | When (target) | Kiro (AI time, on the Mac) | Uma in parallel (human/machine time) | Exit check |
|---|---|---|---|---|
| **P0 Setup** | Thu 10 Dec, evening (1.5–2 h) | Open the repo; confirm steering is loaded; start P1 | Install the **UTM Ubuntu 24.04 ARM VM** on the Mac (`docs/01` §1b). Install the **Ubuntu 24.04 VM on the PC's Windows** (D14, `docs/01` §1; no repartitioning). Run the **VM network verification gate** G1–G7 (`docs/01` §1). Confirm D1, D14, D15, D16 are recorded. Ask the lender for the Wi-Fi device | Mac VM + PC VM: `MODULES_OK`, `CAKE_OK`; gate result in `HANDOFF.md` |
| **P1 Foundation** (spec 01) | Thu 10 Dec, night (~1 h AI) | Waves A→C | PC VM: tools + checks (`docs/01` §2–3); lab baseline 5 × none + 5 × cake (~20 min machine); capture `fixtures/real_*` | `scripts/test.sh` green; baseline in `results/lab-baseline/` |
| **P2 Sense + Brain** (specs 02 + 03 in parallel) | Fri 11 Dec, early morning (~1.5–2 h AI) | Spec 02 and spec 03 waves together | Check the USB-C→A adapter / UE300 for Topology B (**D2 checkpoint Fri 12:00**) | Tests green; parsers pass on `real_*` fixtures |
| **P3 Act & safety** (spec 04) | Fri 11 Dec, morning (~2 h AI + 1 h VM) | Waves A→D. **[hard] tasks on the strongest model** (D15) | Run task 6 (VM smoke), task 8 (VM gate) and task 9 by hand in the VM; paste the outputs to Kiro. **D6:** try cake-autorate in the VM for at most 30 min | Daemon runs in the lab; `--reset` leaves no trace; safe mode on Ctrl-C |
| **P4 UI + Experiments + ML** (specs 05, 06, 07 in parallel) | Fri 11 Dec, afternoon–evening (~2.5–3 h AI + 1 h ML recording) | Three specs in parallel waves (watch memory). **D3 checkpoint Fri 18:00** (Wi-Fi device FULL or PARTIAL) | VM: ML session recording (07/3, scripted). Prepare client devices (`docs/12` §2). Flash the ESP32 sketch | Dashboard in replay; `results/ml/report.md`; runner smoke S1/S2 |
| **D5 checkpoint** | **Fri 11 Dec, 22:00** | | Topology B verified? If yes include S5, else S5 = future work | Outcome in `HANDOFF.md` |
| **P5 Full lab matrix** | Fri 11 Dec, night → Sat morning (~1.5 h machine; must finish before 10:00) | Fix-only tasks if something fails | **In the PC's Ubuntu VM:** `git pull`; `lab/run_matrix.sh` (S1–S3 + F, 4 arms, N = 5); then `analysis/summarize_matrix.py`. Netns lab only: no mobile data used | `results/<date>/REPORT.md` filled |
| **P6 Test day with Kesav** (tentative slot, D1) | **Sat 12 Dec, 10:00–15:00** | On standby for fixes | Kesav brings both laptops to Uma's home. Re-run gate G1–G7 first. Real home (Topology A; B only if verified), S1 real, S4 Wi-Fi (FULL or PARTIAL per D3), ☆ S5. Mobile data capped at 2 GB per SIM (D17). **Record the video clips** per `docs/05` §3. Kesav runs client roles (`docs/12` §4) | REAL HOME rows in REPORT; raw clips saved; `data_usage.csv` |
| **Code freeze** (internal) | **Sat 12 Dec, 18:00** (moved after the test day) | After this: only results, analysis and docs | | Tag `code-freeze` |
| **P7 Deliverables** (spec 08) | Sat 12 Dec, evening (~1.5 h AI) | SETUP, LICENSES, architecture diagram, **deck content + charts** (D9) | **Uma designs the slides by hand in the template** (D9); check every number against REPORT | Deck v1; checklist `docs/06` complete |
| **P8 Video + submit** | Sun 13 Dec, 08:00–18:00 (internal target) | — | Edit in **CapCut** (D10), voice-over by **Uma and Kesav** (D11), captions, ≤ 3:00; final checks (`docs/06`, security/secrets/privacy scans, roll numbers); **D12 decision Sun 12:00** (repo public or stays private); **upload by 18:00** | Confirmation screenshot; tag `round2-submitted` |

## Deadlines
- **Official submission deadline: UNVERIFIED.** `docs/reference/round2_updates_and_ideas.md` records "13 Dec 2026, 23:59 IST" (portal screenshot of unclear source) and a team target of 18:00. The brief PDF could not be text-extracted here. Uma must confirm on the portal. Do not rely on 23:59.
- Internal checkpoints (not the deadline): code freeze Sat 12 Dec 18:00; submission target Sun 13 Dec 18:00.
- The Sat 10:00–15:00 test slot is **tentative** (D1). If it moves, the freeze moves with it, and P7 and P8 shrink.

## Conditional checkpoints (record each outcome in `HANDOFF.md`)

| Checkpoint | When | Condition | If met | If not met |
|---|---|---|---|---|
| **D14 VM gate** (G1–G7, `docs/01` §1) | Thu 10 Dec (P0), re-check on Sat before P6 | VM sees the NICs/USB tether, forwards, shapes, and real client traffic crosses it | Real tests labelled REAL HOME | Report the blocker to Uma, label results EMULATED, reassess before changing the install method |
| **D2 Topology** | Fri 11 Dec 12:00 | B only if the adapter is in hand and B is verified | Add Topology B | Stay on Topology A |
| **D3 Wi-Fi device** | Fri 11 Dec 18:00 | Compatible hardware available and verified (`iw phy` AIRTIME/AQL) | FULL level | PARTIAL level |
| **D5 S5** | Fri 11 Dec 22:00 | Topology B works | Include S5 | S5 = future work |
| **D6 cake-autorate** | Fri 11 Dec (P3) | Working in the VM within 30 min | Include `autorate` arm | Skip, document the reason |
| **D17 data log** | Every real run, Sat 12 Dec | Cumulative per SIM < 2 GB | Continue | Stop mobile-data runs; use Jio fibre or skip |
| **D12 repo** | Sun 13 Dec 12:00 | Rules permit public repos and the scans pass | Make public | Keep private; share per the rules |

Record, for each: the date/time, the actual outcome, any blocker, and the fallback taken. Label simulated and real-world results separately, and list skipped experiments with reasons.

**If behind schedule, cut in this order:**
1. ☆ S5;
2. ☆ autorate arm;
3. ☆ MLLocator;
4. the S3 extra namespaces (keep S1 + S2);
5. LightGBM (keep the rules + the honest note).

Never cut safety, rollback or the honest labels.

## Phase notes

**P0:** the PC runs Ubuntu **in a VM on Windows** (D14); no dual-boot, no repartitioning. If the VM gate fails, the UTM VM and the PC VM still run the whole lab (EMULATED results stay valid). Real-home claims then wait for Uma's decision on a changed install method, or are dropped with a note (`docs/13`).

**P1–P4:** start each phase with `prompts/PHASE_START.md`, then one task per chat (`prompts/NEW_TASK.md`). Kiro's "Run all tasks" on a spec also works; it respects the waves.

**P3 / P4 manual Linux steps:** Kiro on the Mac can't run root/Linux commands in the VM. Kiro writes the commands; Uma runs them in the VM (or over SSH from the Mac terminal) and pastes the output back.

**P5:** the PC's Ubuntu VM pulls the code from git. Never copy files by hand between machines.

**P6:** follow `docs/12` §4 (runbook). Each real run is a short controlled run (about 2 min). Mobile data is limited to **2 GB per SIM per test day, cumulative** (D17): log usage per run, stop before the limit, and use Jio fibre for data-intensive runs. Record screen + phone clips while the runs happen.

**P7:** Kiro produces slide content (`deck/content.md`: per-slide text, numbers with labels and N, source paths) and charts (`results/<date>/charts/`). Kiro does not design or build the slides. Uma designs them by hand in the template (D9).
