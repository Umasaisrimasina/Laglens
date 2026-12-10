# P0 · Setup (Wed 10 Dec, evening, ~1.5–2 h; mostly human time)

**Goal:** three environments ready (Mac + Kiro, UTM Linux VM, PC with Ubuntu) and the first decisions made.

## Ready first
- The repo is cloned on the Mac.
- Kiro is installed and signed in.
- A USB stick of 16 GB or more (for the PC).
- The PC is backed up.

## Requirements (true at the end)
- R0.1 Kiro opens `laglens-build/` and lists the 7 steering files and 8 specs; Python 3.12 venv active; `git push` works from the Mac.
- R0.2 The UTM Ubuntu 24.04 ARM VM prints `MODULES_OK` and `CAKE_OK` (`docs/01` §1b, §3).
- R0.3 The PC runs Ubuntu 24.04 VM on the PC's Windows (D14; VMware Workstation or VirtualBox, not Hyper-V), prints `MODULES_OK` and `CAKE_OK`, and its versions are in `HANDOFF.md`.
- R0.4 `DECISIONS.md` D1, D14, D15 and D16 are answered.
- R0.5 The Wi-Fi device has been requested from the lender (D3 pending is fine).

## Steps (do in this order, with overlap)
1. **Mac (10 min):**
   - **Python 3.12:** macOS's built-in `python3` is 3.9, which is too old. Run `brew install python@3.12` (or use the python.org installer). Check with `python3.12 --version`.
   - In `laglens-build/`: `python3.12 -m venv .venv && source .venv/bin/activate`. Select `.venv` as Kiro's Python interpreter.
   - **GitHub push works:** `git push` from the Mac succeeds (sign in with `gh auth login` or an SSH key) so Kiro can commit and push.
   - Kiro → Open Folder `laglens-build/`. Check **Steering** (7 files) and **Specs** (8) in the Kiro panel.
2. **Mac (start, then leave it running):** UTM VM install (`docs/01` §1b).
3. **PC (in parallel, ~1–1.5 h):** install the Ubuntu 24.04 VM on Windows (D14, `docs/01` §1; VMware Workstation or VirtualBox, not Hyper-V; no repartitioning; USB passthrough for the tethered phone / UE300 / ALFA; bridged adapter on the PC Ethernet), then tools (§2) and checks (§3).
4. **Kiro (while installs run):** paste the prompt below, then go straight to P1. Kiro's work doesn't need the VM yet.
5. **VM (when ready):** §2 tools + §3 checks; `git clone` the repo inside the VM.
6. Answer D1, D14, D15, D16 in `DECISIONS.md`. Message the lender (`docs/reference/borrow_list.md`).

## Kiro prompt
```
Read INDEX.md, STATUS.md, HANDOFF.md (top entry) and phases/P0_setup.md. Confirm in 5 lines that you
see the 7 steering files and the 8 specs, and list any file INDEX.md mentions that is missing.
Don't write code yet. Then read phases/P1_foundation.md and tell me the wave plan for spec 01.
```

## Exit checklist
- [ ] R0.1
- [ ] R0.2
- [ ] R0.3
- [ ] R0.4
- [ ] R0.5
- [ ] `STATUS.md` → Environment checks ticked
