# 06 · Deliverables checklist (brief → where → status)

Tick `[x]` when done and fill in the path. Spec 08, task 6 makes sure no row is blank before submission. Live progress: `STATUS.md`.

## Expected output and acceptance evidence (brief)

| ✓ | Brief item | Where it lives | Spec / phase |
|---|---|---|---|
| [ ] | Traffic-class and link-capacity estimator | `laglens/brain/classifier.py`, `laglens/brain/estimator.py`, `results/ml/report.md`, S2 table | 03, 07 / P2, P4 |
| [ ] | Dynamic QoS policy engine and enforcement module | `laglens/act/policy.py`, `laglens/act/enforcer.py`, `laglens/act/verify.py` | 04 / P3 |
| [ ] | Dashboard: latency, jitter, loss, throughput, queue depth, fairness | `laglens/ui/`, screenshot on slide 9 | 05 / P4 |
| [ ] | Automated baseline-versus-optimized experiments | `lab/run_matrix.sh`, `scenarios/`, `results/<date>/REPORT.md` | 06 / P4–P5 |
| [ ] | API or UI for temporary service intent | `POST /api/intent/boost` + dashboard form | 05 / P4 |
| [ ] | Architecture diagram (device, edge, network, data, analytics, UI) | `docs/architecture.png`, slide 4 (source `docs/07_HLD.md` §2) | 08 / P7 |
| [x] | Setup guide: prerequisites, exact versions, commands, configuration, verification | `SETUP.md` | 08 / P7 |
| [ ] | Scripted demo: reset → condition → collect evidence → result report | `lab/demo.sh` | 06 / P4–P5 |
| [ ] | Known-limitations section (hardware, certification, scale, proprietary integration) | `docs/00_SOLUTION.md` §8, `docs/09` §6, slide 10, `REPORT.md` | 08 / P7 |

## Constraints (brief)

| ✓ | Constraint | Evidence |
|---|---|---|
| [ ] | No decryption | Classifier feature list (`docs/02` §5.6); nDPI offline only |
| [ ] | Linux tc / open enforcement | `laglens/net/commands.py` (`docs/02` §6) |
| [ ] | IPv4 + IPv6 | nft `inet` table with v6 sets; lab dual-stack; one IPv6 run in REPORT |
| [ ] | Rollback + no starvation | `verify.py`, safe mode, CAKE tin floors, bulk guard; S3 starvation check |
| [ ] | Classifier confidence + correction | `classify` events with confidence; `/api/intent/correct` |
| [x] | Third-party licences documented | `LICENSES.md` |
| [ ] | Generated data + impairment settings included | `manifest.txt` per run, `scenarios/*.json`, `ml/generators/` |
| [ ] | Emulation labelled + model and limits explained | `REPORT.md` labels; `SETUP.md` "Emulation model and limits" |
| [ ] | No secrets in git; example secrets fictitious | `.gitignore`, `docs/09` §7 pre-push check |
| [ ] | Bounded, observable, reversible; failure → safe state | TTLs, decision log, `--reset`, safe mode, systemd `ExecStopPost` |

## Round-2 submission

| ✓ | Item |
|---|---|
| [ ] | 10-slide PPT (+ PDF): `deck/LagLens_Round2.pptx` exists (10 slides); the PDF on disk is stale, Uma re-exports it by hand. Portal limit: PDF at most 10 MB (target 9.5 MB) |
| [ ] | 3-minute video: text, captions, teleprompter, edit guide and assets exist; clips and edit pending. Portal limit: at most 50 MB and 3:00 (target 45 MB, 2:55; plan 2:40) |
| [x] | Repo link / prototype evidence: `github.com/Umasaisrimasina/Laglens` on slide 10 (the portal has no repo field); public or private is D12 |
| [x] | Number check: every number on slides, narration, teleprompter, captions and README matches its source (`SUBMISSION_CHECKLIST.md` section 1b, 13 Dec) |
| [ ] | Portal: select "Case Study 3_MCV_Adaptive QoS Engine for Mixed Home Broadband Traffic", upload PDF, upload video, Submit (`SUBMISSION_CHECKLIST.md` section 7) |
| [ ] | Submitted on the portal before the official deadline (**UNVERIFIED**: recorded as 13 Dec 23:59 IST, confirm on the portal; internal target Sun 13 Dec 18:00) + confirmation screenshot |
| [ ] | Before the repo link is shared: security, secrets and privacy scans done; public only if hackathon rules permit (D12), otherwise share privately |
