# Build phases: one runbook per phase

Do them in order. Each file has:
- the **goal**;
- **what must be ready first**;
- the **requirements**: what must be true at the end, linked to the spec requirement numbers;
- the **steps** for Kiro and for you;
- the exact **prompt** to paste into Kiro;
- the **exit checklist**.

The detailed code requirements live in the Kiro specs: `../.kiro/specs/<NN-name>/requirements.md`, `design.md` and `tasks.md`. That folder starts with a dot, so it's **hidden in Finder** (press `Cmd + Shift + .` to show it). Kiro shows it under **Specs**.

| Phase | File | Spec(s) | Target (IST) |
|---|---|---|---|
| P0 | [P0_setup.md](P0_setup.md) | — | Wed 10 Dec, evening |
| P1 | [P1_foundation.md](P1_foundation.md) | 01 | Wed 10 Dec, night |
| P2 | [P2_sense_brain.md](P2_sense_brain.md) | 02 + 03 | Thu 11 Dec, early morning |
| P3 | [P3_act_safety.md](P3_act_safety.md) | 04 | Thu 11 Dec, morning |
| P4 | [P4_ui_experiments_ml.md](P4_ui_experiments_ml.md) | 05 + 06 + 07 | Thu 11 Dec, afternoon–evening |
| P5 | [P5_lab_matrix.md](P5_lab_matrix.md) | — (runs) | Thu night → Fri morning |
| P6 | [P6_test_day.md](P6_test_day.md) | — (runs + recording) | Fri 12 Dec, 10:00–15:00 · freeze 18:00 |
| P7 | [P7_deliverables.md](P7_deliverables.md) | 08 | Fri 12 Dec, evening |
| P8 | [P8_video_submit.md](P8_video_submit.md) | — | Sat 13 Dec, by 18:00 |

At the end of every phase:
1. tick it in `../STATUS.md`;
2. note the credits used;
3. `git push`;
4. `git tag p<N>-done`.
