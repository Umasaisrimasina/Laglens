# Impact report: final decisions D1–D17 (10 Dec 2026, ~23:00 IST)

Docs-only change. No code written, nothing installed, no git init. Calendar used: Thu 10, Fri 11, Sat 12, Sun 13 Dec 2026.

## Files changed
- **Decisions and state:** `DECISIONS.md` (rewritten: Decision column verbatim, corrected decide-by dates, rules, execution notes, open items), `HANDOFF.md` (new top entry), `STATUS.md` (P0-P8 re-dated, VM gate, conditional checkpoints, blockers), `INDEX.md`, `README.md`.
- **Docs:** `docs/00_SOLUTION.md`, `01_SETUP_PC_AND_HARDWARE.md` (section 1 rewritten as Ubuntu VM + gate G1-G7; Topology B/C conditions; data limit), `02_MODULES_AND_INTERFACES.md` (dashboard host default, section 7 access rules, D8), `03_BUILD_PLAN.md` (schedule re-dated, deadlines, checkpoint table), `04_TEST_PLAN.md` (REAL vs EMULATED label rules, D6/D5/D7, new section 9 data budget), `05_DECK_AND_VIDEO.md` (D9/D10/D11, privacy section), `06_DELIVERABLES_CHECKLIST.md` (deadline row marked UNVERIFIED, repo-scan row; mandatory items unchanged), `07_HLD.md`, `09_SECURITY.md` (T1, T14, new T15/T16, repo visibility), `11_KIRO_WORKFLOW.md` (D15), `12_TEST_DEVICE_KIT.md` (Sat runbook, VM gate step, data log, section 3b), `13_RISKS.md` (R1, R4, R6, R12, R13 rewritten; R15-R18 added).
- **Reference (history notes and weekday fixes only):** `docs/reference/round2_updates_and_ideas.md`, `hardware_plan_history.md`.
- **Steering:** `.kiro/steering/{security,tech,product,workflow}.md`.
- **Specs:** `04-act-safety` (requirements, design, tasks: `deploy/vm_gate.sh`, LAN-only firewall rule), `05-ui-api` (requirements, design, tasks), `06-experiments` (requirements, design, tasks: `data_budget.py`, separate result folders), `07-ml/requirements.md`, `08-deliverables` (requirements, design, tasks: no `build_deck.py`).
- **Configs:** `configs/lab.json`, `configs/home_pc.json` (dashboard host `0.0.0.0` changed to `127.0.0.1`; JSON validated). `.gitignore` already ignores `configs/*.local.json`, unchanged.
- Unchanged by design: `docs/06` mandatory items, `lab/`, `tools/`, `fixtures/`.

## Contradictions found and resolved
1. **Weekdays:** old docs used Wed 10 / Thu 11 / Fri 12 / Sat 13 Dec; correct is Thu / Fri / Sat / Sun. Fixed everywhere except where noted as history.
2. **Code freeze vs test day:** freeze was Fri 18:00 and test day Fri 10:00-15:00, with the schedule one day early. Now test day Sat 12 Dec 10:00-15:00 (tentative), freeze Sat 12 Dec 18:00, submission target Sun 13 Dec 18:00.
3. **Dual boot (D14):** removed from docs/00, 01, 03, 13, STATUS, tech steering, hardware history (marked superseded). Risk R1 now covers the VM instead of disk problems.
4. **5 GB budget (D17):** replaced by 2 GB per SIM per test day, cumulative, per SIM; kept only struck-through in DECISIONS recommendation column. docs/09 T14, docs/12, docs/13 R6 and spec 06 updated.
5. **Localhost-only vs LAN auth (D13):** docs/09, steering, spec 05 said "bind 127.0.0.1, LAN with token" while both configs set `host: 0.0.0.0`, which would expose the control API on the WAN-facing side of a NAT gateway. Configs set to loopback; LAN mode binds the LAN IP only, with token, Host check, no CORS, LAN-only firewall rule, and refuses to start without a token.
6. **Deck flow (D9):** `deck/build_deck.py` (Kiro builds deck v1) replaced by `deck/content.md` + charts; Uma designs slides.
7. **Video (D10, D11):** iMovie/DaVinci and Uma-only narration replaced by CapCut and a two-person narration split in the script table.
8. **Classifier/LLM (D7, D8):** docs/02 and docs/09 said an optional LLM rephraser; now templates only, LLM is future work.
9. **Spec task numbering:** spec 04 gained tasks 8 (VM gate) and 9; spec 06 gained task 10; STATUS counts updated (0/9, 0/10).
10. **Repo public (D12):** old recommendation was public after a scan; now private until the scans pass and rules permit.

## Technical blockers and dependencies
- **VM networking vs real shaping (D14):** CAKE/IFB in a VM only governs real client traffic if the LAN NIC is bridged, the tether (or second NIC) is passed through to the VM, forwarding is on, and Windows does not share or bridge those interfaces. Host NAT would hide client traffic. Gate G1-G7 (`docs/01` section 1) decides REAL HOME labelling. Unknowns: hypervisor choice, USB 2/3 passthrough of the phone, NIC offloads in the guest, a single Ethernet port (Topology A) serving both Jio-router LAN and the VM bridge. If the gate fails: report to Uma, label EMULATED, no repartition or native install without approval.
- **2 GB per SIM vs test matrix (D17):** one 2-minute run at 40 Mbit/s uses about 600 MB, so roughly three such runs per SIM per day. Real-home matrix must be small; heavy runs go to Jio fibre or EMULATED. Needs the usage monitor (`scenarios/data_budget.py`, `data_usage.csv`) before test day. Counters must persist across runs within the day.
- **Topology B / S5 / FULL Wi-Fi (D2, D3, D5):** all depend on hardware not yet confirmed (USB-C to USB-A adapter or UE300, borrowed AP or ALFA). Second USB Ethernet adapter must also pass through to the VM. Checkpoints Fri 12:00, 18:00, 22:00.
- **Compressed schedule:** P1-P4 happen Thu night and Fri, the P5 matrix must finish before Sat 10:00, and only Sat evening remains between freeze and P7. R16 added; cut order in docs/03 still applies.
- **LAN auth vs "localhost":** the VM's localhost is not the Windows host's localhost. Use an SSH tunnel for loopback viewing from Windows/Mac; use the LAN-IP bind with token for phones.
- **P3 tasks 6/8/9** now need a live client for the gate; Uma must run them by hand.
- **Privacy (D16):** public screenshots need synthetic names; the demo config must differ from `home_pc.local.json`.

## Open items for Uma
- **Official submission deadline is UNVERIFIED.** Only a recorded note (13 Dec 23:59 IST, portal screenshot of unclear source; team target 18:00) exists, and the brief PDF has no extractable text. Confirm on the portal.
- Do hackathon rules permit a public repo (D12)?
- Hypervisor and passthrough capability of the PC (gate result).
- Kesav's availability for Sat 12 Dec 10:00-15:00 (D1 is tentative).

## Verification done
- Grep for dual boot, 5 GB, iMovie, DaVinci, build_deck, wrong weekday pairs, localhost-only wording: remaining hits are DECISIONS.md recommendation/option columns, execution notes, "superseded" notes, and the history note in `hardware_plan_history.md`.
- JSON configs parse. No em dashes in new text.
- Not verifiable here: any hardware, VM or network behaviour (nothing was run).
