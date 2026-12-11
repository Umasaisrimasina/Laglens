# P5 · Full lab matrix on the PC (Thu night → Fri morning, ~1.5 h machine + fixes)

**Goal:** every EMULATED number for the deck, reproducible, with manifests.

## Ready first
- [ ] **Mandatory:** Run `deploy/vm_gate.sh` G1-G7 on the PC VM with a real client (spec 04 task 8); record in HANDOFF; if a gate fails stop and report to Uma (D14).
- P4 done.
- The PC's Ubuntu VM (VMware Workstation or VirtualBox, not Hyper-V; netns lab only, so no USB or bridge needed): `git pull`; `MODULES_OK` / `CAKE_OK`; nothing else heavy running.

## Requirements
- R5.1 S1, S2, S3 and F × arms none / static / laglens (+ ☆ autorate) × **N = 5**, interleaved; every run has a `manifest.txt` (kernel, versions, impairments, seed, label EMULATED).
- R5.2 One IPv6 S1 run (brief: IPv6).
- R5.3 `results/<date>/REPORT.md` with every table from `docs/04` §7, including CPU and "results that don't favour us".
- R5.4 Charts (black/grey) in `results/<date>/charts/`.
- R5.5 `lab/demo.sh` runs start to finish (dashboard open). **Record clips C5 and C8** (`docs/05` §3).
- R5.6 `STATUS.md` → headline numbers filled from REPORT (label + N).

**Limitation:** the lab runs inside a VM, so VM timing noise applies. List it in REPORT next to the EMULATED label.

## Steps (in the PC's Ubuntu VM)
```bash
cd laglens-build && git pull
sudo ./lab/run_matrix.sh --scenarios S1,S2,S3,F --arms none,static,laglens --runs 5   # exact flags per spec 06
python3 analysis/summarize_matrix.py results/<date>
python3 analysis/make_charts.py results/<date>
sudo ./lab/demo.sh        # while screen-recording (C5, C8)
git add results/<date>/REPORT.md results/<date>/charts results/<date>/*/*/*/summary.json && git commit -m "P5: lab matrix" && git push
```
If a run fails, give Kiro the last 30 lines in a **new chat** with `prompts/FIX_FAILING_TEST.md`. Re-run only the failed cells.

## Exit checklist
- [ ] Spec 04 task 8: `deploy/vm_gate.sh` G1-G7 passed on the PC VM with a real client, recorded in HANDOFF
- [ ] R5.1–R5.6
- [ ] tag `p5-done`
