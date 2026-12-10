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

## Schedule (IST)

| Phase | When (target) | Kiro (AI time, on the Mac) | Uma in parallel (human/machine time) | Exit check |
|---|---|---|---|---|
| **P0 Setup** | Wed 10 Dec, evening (1.5–2 h) | Open the repo; confirm steering is loaded; start P1 | Install the **UTM Ubuntu 24.04 ARM VM** on the Mac (`docs/01` §1b). Start the **PC dual-boot Ubuntu** (`docs/01` §1). Answer `DECISIONS.md` D1, D14, D15, D16. Ask the lender for the Wi-Fi device | VM + PC: `MODULES_OK`, `CAKE_OK` |
| **P1 Foundation** (spec 01) | Wed 10 Dec, night (~1 h AI) | Waves A→C | PC: tools + checks (`docs/01` §2–3); lab baseline 5 × none + 5 × cake (~20 min machine); capture `fixtures/real_*` | `scripts/test.sh` green; baseline in `results/lab-baseline/` |
| **P2 Sense + Brain** (specs 02 + 03 in parallel) | Thu 11 Dec, early morning (~1.5–2 h AI) | Spec 02 and spec 03 waves together | Buy the USB-C→A adapter / UE300 if going for Topology B (D2) | Tests green; parsers pass on `real_*` fixtures |
| **P3 Act & safety** (spec 04) | Thu 11 Dec, morning (~2 h AI + 1 h VM) | Waves A→D. **[hard] tasks on the strongest model if Auto fails twice** | Run task 6 (VM smoke) and task 8 by hand in the VM; paste the outputs to Kiro | Daemon runs in the lab; `--reset` leaves no trace; safe mode on Ctrl-C |
| **P4 UI + Experiments + ML** (specs 05, 06, 07 in parallel) | Thu 11 Dec, afternoon–evening (~2.5–3 h AI + 1 h ML recording) | Three specs in parallel waves (watch memory) | VM: ML session recording (07/3, scripted). Prepare client devices (`docs/12` §2). Flash the ESP32 sketch | Dashboard in replay; `results/ml/report.md`; runner smoke S1/S2 |
| **P5 Full lab matrix** | Thu 11 Dec, night → Fri morning (~1.5 h machine) | Fix-only tasks if something fails | **On the PC:** `git pull`; `lab/run_matrix.sh` (S1–S3 + F, 4 arms, N = 5); then `analysis/summarize_matrix.py` | `results/<date>/REPORT.md` filled |
| **P6 Test day with Kesav** | Fri 12 Dec, 10:00–15:00 | On standby for fixes | Real home (Topology A/B), S1 real, S4 Wi-Fi (FULL or PARTIAL per D3), ☆ S5. **Record the video clips** per `docs/05` §3. Kesav runs client roles (`docs/12` §4) | REAL HOME rows in REPORT; raw clips saved |
| **Code freeze** | **Fri 12 Dec, 18:00** | After this: only results, analysis and docs | | Tag `code-freeze` |
| **P7 Deliverables** (spec 08) | Fri 12 Dec, evening (~1.5 h AI + 2 h polish) | SETUP, LICENSES, architecture diagram, deck v1 from the template | Polish the deck by hand (D9); check every number against REPORT | Deck v1; checklist `docs/06` complete |
| **P8 Video + submit** | Sat 13 Dec, 08:00–18:00 | — | Edit (D10), voice-over (D11), captions, ≤ 3:00; final checks (`docs/06`, secrets scan, roll numbers); **upload by 18:00** | Confirmation screenshot; tag `round2-submitted` |

**If behind schedule, cut in this order:**
1. ☆ S5;
2. ☆ autorate arm;
3. ☆ MLLocator;
4. the S3 extra namespaces (keep S1 + S2);
5. LightGBM (keep the rules + the honest note).

Never cut safety, rollback or the honest labels.

## Phase notes

**P0:** if the PC dual-boot fails or takes too long, the UTM VM runs the whole lab (EMULATED results are still valid). Real-home tests then need the PC later, or are dropped with a note (`docs/13`).

**P1–P4:** start each phase with `prompts/PHASE_START.md`, then one task per chat (`prompts/NEW_TASK.md`). Kiro's "Run all tasks" on a spec also works; it respects the waves.

**P3 / P4 manual Linux steps:** Kiro on the Mac can't run root/Linux commands in the VM. Kiro writes the commands; Uma runs them in the VM (or over SSH from the Mac terminal) and pastes the output back.

**P5:** the PC pulls the code from git. Never copy files by hand between machines.

**P6:** follow `docs/12` §4 (runbook). Each real run lasts 2–3 min (mobile data, D17). Record screen + phone clips while the runs happen.
