# P4 · UI/API + Experiments + ML: specs 05, 06 and 07 in parallel (Thu 11 Dec, afternoon–evening, ~2.5–3 h AI + ~1 h ML recording)

**Goal:** the plain dashboard and intent API, one scenario runner for lab and home, the experiment matrix and demo, the client kit, and the AI-vs-baseline evidence.

## Ready first
- P3 done.
- The VM works.
- The ESP32 + Arduino IDE are on the Mac (for 06/8).

## Requirements
**UI/API** (spec 05, Req 1–6):
- R4.1 Endpoints per `docs/02` §7; localhost default; token off localhost (401); bad input 422; third boost 409; rate limit.
- R4.2 The dashboard shows latency, jitter, loss, throughput, queue delay per tin and Jain, plus level, verdict, actions, boosts countdown and Lag Reports, in **`docs/10_UI_STYLE.md` style** (white/black/grey, no CDN).
- R4.3 `--replay fixtures/sample_decisions.jsonl` works on macOS.
- R4.4 A boost through the API → `intent` + `action` events.

**Experiments** (spec 06, Req 1–8):
- R4.5 One `scenarios/runner.py` for lab and home. **[hard]**
- R4.6 Testbed extended (`laglens` arm, TV/game namespaces; ☆ autorate, ☆ isp2).
- R4.7 S1, S2, S3, F JSON (+ S4 real, ☆ S5).
- R4.8 `run_matrix.sh` interleaved with a manifest; `demo.sh` reset → condition → collect → report.
- R4.9 `summarize_matrix.py` → `REPORT.md` tables (`docs/04` §7); charts in black/grey; anonymised.
- R4.10 `clients/` role scripts (sh + ps1) + the ESP32 sketch (`secrets.h` git-ignored).

**ML** (spec 07, Req 1–5):
- R4.11 Generators per class (half on random ports).
- R4.12 The recorder uses the same `features()`.
- R4.13 Session split; LightGBM; abstain threshold.
- R4.14 `results/ml/report.md`: rules vs ML (macro-F1, abstain, ms/prediction), reported honestly.

## Steps
1. New chat → prompt. Wave A across the specs (05/1, 05/3, 06/1, 06/2, 06/7, 06/8, 07/1, 07/2) can run in parallel. **Watch memory**: the VM is probably running, so yellow is likely; then go 2 at a time.
2. **Manual (VM):** 06/9 smoke S1/S2 once per arm; 07/3 record ≥ 6 sessions per class (~1 h, scripted; let it run while Kiro does 05/06 tasks).
3. Flash the ESP32 sketch from the Mac.
4. Prepare the client devices per `docs/12` §2 (Windows laptops need iperf3/irtt). Message Kesav with what to install, or install on test day.

## Kiro prompt
```
Phase P4. Read INDEX.md, HANDOFF.md (top), .kiro/specs/05-ui-api/*, 06-experiments/*, 07-ml/*,
docs/02 §7–§9, docs/04, docs/10_UI_STYLE.md, docs/12 §2. Build one combined wave plan across the
three specs (no two tasks writing the same file), sized by memory pressure (the Linux VM is running).
After my "go", run with sub-agents, basic tests, review only on failure, commit per task, and update
tasks/STATUS/INDEX/HANDOFF. For VM steps give me commands and wait for output.
```

## Exit checklist
_Status 11 Dec: software for R4.1-R4.12 is written and unit-tested on the Mac. Pending (VM/hardware/user): 06/9 smoke, 07/3 recording, R4.13-R4.14 numbers, locator tuning, ESP32 flash, browser check, client prep. Exact commands: HANDOFF.md top entry._
- [ ] R4.1–R4.14 (☆ items optional)
- [ ] Tune the locator 300 s baseline on real traces: a long congestion episode can be absorbed into the baseline and flip the verdict to NONE (deferred from P2, see HANDOFF.md)
- [ ] tag `p4-done`
