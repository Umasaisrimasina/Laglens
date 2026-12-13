# INDEX: where everything is

**AI sessions: read this before searching.** Open only the files you need. **Update this file whenever you add, move or rename a file** (status: `planned` → `done`).

## 1. Find it fast

| I need… | Go to |
|---|---|
| What LagLens is | `docs/00_SOLUTION.md` |
| Rules for AI work | `.kiro/steering/*.md` |
| Step-by-step runbook for a phase | `phases/P0…P8` (`phases/README.md`) |
| What to do next | `STATUS.md` → the first unticked item; then that spec's `tasks.md` |
| Notes from the last session | `HANDOFF.md` (top entry) |
| A module's inputs/outputs/states/failure/success | `docs/02_MODULES_AND_INTERFACES.md` §5.x |
| Data types | `docs/02` §2 → `laglens/core/contracts.py` |
| Config format | `docs/02` §3, `configs/lab.json` |
| Decision-log events | `docs/02` §4, `fixtures/sample_decisions.jsonl` |
| tc / nft / iw / ip commands | `docs/02` §6 → `laglens/net/commands.py` |
| HTTP API | `docs/02` §7 |
| Architecture (layers, deployment) | `docs/07_HLD.md` |
| Classes, sequences, state machines | `docs/08_LLD.md` |
| Security rules and threat model | `docs/09_SECURITY.md`, `.kiro/steering/security.md` |
| UI colours and layout | `docs/10_UI_STYLE.md` |
| Models, sub-agents, memory, context | `docs/11_KIRO_WORKFLOW.md` |
| Scenarios, metrics, report tables | `docs/04_TEST_PLAN.md` |
| Test-day devices and Kesav's runbook | `docs/12_TEST_DEVICE_KIT.md` |
| Risks and fallbacks | `docs/13_RISKS.md` |
| Deck and video | `docs/05_DECK_AND_VIDEO.md` |
| Brief requirement → evidence | `docs/06_DELIVERABLES_CHECKLIST.md` |
| PC / VM / network setup, VM gate | `docs/01_SETUP_PC_AND_HARDWARE.md` |
| Conditional checkpoints and deadlines | `docs/03_BUILD_PLAN.md`, `DECISIONS.md` |
| Mobile-data budget (2 GB per SIM per day) | `docs/04_TEST_PLAN.md` §9, `docs/12` §3b |
| The original brief | `docs/reference/CaseStudy3_brief.pdf` |

## 2. Planning and docs (done)

| Path | What |
|---|---|
| `README.md` | Start here |
| `AGENTS.md` | Pointer for any AI tool → steering |
| `INDEX.md` | This file |
| `STATUS.md` | Progress checklist |
| `DECISIONS.md` | Uma's final decisions D1–D17 (Decision column authoritative) |
| `HANDOFF.md` | Session notes |
| `FINAL_RESULTS_PLACEHOLDERS.md` | Canonical corrected REAL HOME rerun results and note separating them from EMULATED results |
| `.kiro/steering/` | `product.md` `tech.md` `structure.md` `testing.md` `security.md` `ui-style.md` `workflow.md` |
| `.kiro/specs/01-foundation/` … `08-deliverables/` | requirements / design / tasks per component group |
| `phases/` | Step-by-step runbooks P0 to P8 (requirements, steps, exit checklist per phase) |
| `docs/00_SOLUTION.md` | Agreed solution |
| `docs/01_SETUP_PC_AND_HARDWARE.md` | Ubuntu VM on the PC's Windows (D14) + VM network gate G1–G7, UTM VM on the Mac, tools, topologies, checks |
| `docs/02_MODULES_AND_INTERFACES.md` | Contracts, config, log, module specs, command recipes, API, data formats |
| `docs/03_BUILD_PLAN.md` | Phases + AI-time schedule |
| `docs/04_TEST_PLAN.md` | Scenarios, arms, metrics, protocol, report tables |
| `docs/05_DECK_AND_VIDEO.md` | 10 slides + 3-minute video (shot list, editing) |
| `docs/06_DELIVERABLES_CHECKLIST.md` | Brief → where → status |
| `docs/07_HLD.md` · `docs/08_LLD.md` | High-level / low-level design |
| `docs/09_SECURITY.md` | Security plan |
| `docs/10_UI_STYLE.md` | Plain white/black/grey UI |
| `docs/11_KIRO_WORKFLOW.md` | How to use Kiro efficiently |
| `docs/12_TEST_DEVICE_KIT.md` | Client devices + test-day runbook |
| `docs/13_RISKS.md` | Risks and fallbacks |
| `docs/14_REAL_HOME_TEST_PLAN.md` | REAL HOME test plan for the Mac/UTM gateway on the Airtel line (draft for review, nothing run yet) |
| `docs/reference/` | Brief PDF, Round-1 slide, research, borrow list (md + xlsx), Wi-Fi settings, judge Q&A, open-source tools |
| `prompts/` | `NEW_TASK.md`, `FIX_FAILING_TEST.md`, `PHASE_START.md` |
| `fixtures/` | Synthetic tool outputs + `EXPECTED.md` + `sample_decisions.jsonl` |
| `configs/lab.json` · `configs/home_pc.json` | Lab and home config (home = placeholders; real values go in git-ignored `configs/home_pc.local.json`, D16) |
| `lab/testbed.sh` · `lab/summarize.py` | Existing emulated-home testbed (CAKE arm not yet run on a real kernel; `tests/test_testbed_shell.py` covers `router_mode` and `run` with stubbed tools; `testbed.sh clear` resets the router) |
| `tests/test_regression_headroom.py` | Closed-loop regression on a simulated link (headroom cap, estimator/policy coordination, double cuts, settle). Simulation, NOT VM evidence |
| `lab/fault_inject.sh` · `lab/mark_check.sh` · `lab/nft_expires.py` · `tests/test_mark_check_shell.py` · `tests/test_nft_expires.py` · `lab/stability.py` · `tests/test_stability.py` · `tests/test_fault_inject_shell.py` | Fault-injection run (ISP rate step under load) and rate-stability report after a verified cut (EMULATED, SMOKE ONLY; Linux run UNVERIFIED) |
| `tests/test_matrix_shell.py` | `run_matrix.sh` retries, naming and dry-run with stubs (Mac-safe) |
| `tools/split_rtt.py` | Passive split RTT from a pcap (research tool) |
| `deck/Teliport S4_Submission Template.pptx` | Slide template (Uma designs the slides in it) |
| `deck/INVENTORY.md` | Round 2 inventory: clips, available numbers with source and N, deck status |
| `deck/LagLens_Round2.pptx` | Round 2 submission deck, 10 slides with speaker notes, built from the template (EMULATED numbers only) |
| `deck/LagLens_Round2_slides/` | Complete ordered 1920x1080 PNG export of the 10 Round 2 deck slides (`slide01.png` through `slide10.png`) |
| `deck/tools/build_deck.py` | Stdlib script that builds the deck (deck tooling, not product code) |
| `deck/LagLens_Video.pptx` | Video deck, 15 slides in narration order (montage as six slides), notes = narration. Clip slides are placeholders naming the file to insert. With embedded clips it becomes large: keep that build uncommitted |
| `deck/tools/build_video_deck.py` | Builds the video deck; copy clips to `video/clips/` and rerun to embed them full-screen (stdlib, deck tooling) |
| `deck/PDF_EXPORT.md` | Why the PDF is not generated here and how to export it by hand |
| `FEATURES.md` | Feature table: status (built + demo-able / measured / not available), evidence files, where shown |
| `SETUP.md` | Short setup guide (prerequisites, install, verify, run, emulation limits); UNVERIFIED items marked |
| `LICENSES.md` | Third-party tools and licences (all UNVERIFIED offline) |
| `SUBMISSION_CHECKLIST.md` | Slide and video text to number to file table (re-checked 13 Dec), scans (anonymisation, secrets), portal upload limits and steps, Uma's by-hand list |
| `video/NARRATION.md` | 2:40 narration with segment map, sources, fallbacks, numbers with label and N, word count check |
| `video/RECORDING_CHECKLIST.md` | Commands and shots for C_S1_none, C_S1_laglens, C_S2_drop, M1 to M6, optional C1 and C7 (clips are git-ignored) |
| `video/TELEPROMPTER.md` | Voice text per segment, large type, total 2:40 |
| `video/captions.srt` | Caption file for CapCut import, timed to the 2:40 narration |
| `video/EDIT_GUIDE.md` | CapCut timeline, labels, captions, export settings, size and length checks (at most 45 MB, 2:55) |
| `video/assets/` | Slide PNGs 01-04, 06, 08, 10 (from the PDF), `card1-6.png`, `label_emulated_lab.png`, `label_real_home.png`; `video/assets/README.md` has the regenerate command |
| `deck/tools/render_slides.swift` | Renders chosen PDF pages to 1920x1080 PNGs (macOS, swift) |
| `deck/tools/render_cards.swift` | Renders the caption cards and corner labels (macOS, swift) |
| `video/OPTIONAL_RUNS.md` | Optional VM runs: S3 N=3, locator bench F, S1v6 |
| `.agents/tasks/task-apply-final-decisions/impact-report.md` | Impact report for the final decisions (changed files, contradictions, blockers) |

## 3. Code (planned → update as built)

| Path | Spec | Status |
|---|---|---|
| `laglens/{core,parsers,metrics,net,sense,brain,act,ui}/__init__.py` (empty package layout) | 01 | done |
| `laglens/core/config.py` · `tests/test_config.py` | 01 | done |
| `laglens/core/decisionlog.py` · `tests/test_decisionlog.py` | 01 | done |
| `laglens/core/validate.py` · `tests/test_validate.py` | 01 | done |
| `laglens/core/shell.py` · `tests/test_shell.py` | 01 | done |
| `laglens/metrics/stats.py` | 01 | done |
| `laglens/net/commands.py` · `tests/test_commands.py` | 01 | done |
| `tests/test_nft_refresh_linux.py` (Linux/root only, skipped elsewhere) | 01 | done |
| `laglens/core/contracts.py` · `tests/test_contracts.py` | 01 | done |
| `scripts/test.sh` · `requirements-ml.txt` | 01 | done |
| `laglens/parsers/{tc,ping,iw,conntrack,iperf3,irtt}.py` · `tests/test_parser_{tc,ping,iw,conntrack,iperf3_irtt}.py` · `tests/_fx.py` | 02 | done |
| `laglens/sense/collector.py` · `tests/test_collector.py` · `tests/test_collector_linux.py` (Linux lab only, skipped elsewhere) | 02 | done |
| `laglens/brain/{estimator,classifier,locator,report}.py` · `tests/test_{estimator,classifier,locator,report}.py` | 03 | done |
| `laglens/act/{probe,enforcer,policy,verify}.py` · `tests/test_{probe,enforcer,policy,verify}.py` | 04 | done |
| `laglens/daemon.py` · `laglens/__main__.py` · `tests/test_daemon.py` | 04 | done |
| `deploy/{pc_gateway_setup.sh,reset.sh,laglens.service,vm_gate.sh}` · `tests/test_deploy.py` | 04 | done (nft rulesets and daemon smoke passed in the UTM VM, task 6; S1 smoke none vs laglens ran, task 9; vm_gate.sh not yet run: task 8 deferred to P5, mandatory hardware) |
| `laglens/ui/{server.py,replay.py,index.html,style.css,app.js}` | 05 | done |
| `scenarios/{runner.py,README.md}` `S1,S1v6,S2,S3,S4,S5,F.json` | 06 | done; S3 and S5 need executor support for tv_dash/game_udp/move_bulk_wan2 (see HANDOFF) |
| `lab/{run_matrix.sh,demo.sh}` (+ testbed extensions) | 06 | testbed extensions done (task 2: `arm`, `clients`, `isp2`, autorate; Linux behaviour unverified); `run_matrix.sh` (interleaved, `--dry-run`, never overwrites) and `demo.sh` done, Linux run pending (06/9) |
| `analysis/{summarize_matrix,make_charts,anonymise}.py` · `tests/test_{analysis,scenarios}.py` | 06 | done (stdlib tables; charts need matplotlib) |
| `scenarios/data_budget.py` (2 GB per SIM per day monitor) · `tests/test_{runner,data_budget}.py` | 06 | done |
| `clients/` (role scripts sh/ps1, README, `esp32_slow_station/`) | 06 | done (ps1 and hardware unverified until test day) |
| `ml/{generators/,record_flows.py,train_classifier.py,evaluate.py,models/}` | 07 | code done (tasks 1, 2, 4 code); recording (task 3) and real report pending |
| `SETUP.md` · `LICENSES.md` · `docs/architecture.{png,svg}` · `deck/content.md` (slide text + numbers; Uma designs the slides by hand, D9) | 08 | planned |
| `docs/15_QUICK_REAL_TEST.md` · `lab/real_quick_orchestrator.sh` · `clients/quick_run.ps1` · `analysis/summarize_real_quick.py` · `tests/test_summarize_real_quick.py` | quick real test | docs/15 done; scripts written by other agents (test file name unverified) |
| `tests/test_<module>.py` | all | planned |
| `results/` | runs | empty |
