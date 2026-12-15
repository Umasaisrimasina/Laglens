# 06 · Public evidence map

This map connects the prototype claims to retained code, tests, measurements, and reviewer-facing artifacts.

## Product capabilities

| Capability | Evidence |
|---|---|
| Traffic classification and line-capacity estimation | `laglens/brain/classifier.py`, `laglens/brain/estimator.py`, `results/ml/report.md`, `results_s2ts/20261212/REPORT.md` |
| Dynamic QoS policy, enforcement, verification, and rollback | `laglens/act/policy.py`, `laglens/act/enforcer.py`, `laglens/act/verify.py`, `tests/test_policy.py`, `tests/test_enforcer.py`, `tests/test_verify.py` |
| Dashboard metrics and temporary service intent | `laglens/ui/`, `POST /api/intent/boost`, `tests/test_ui_server.py`, deck slide 9 |
| Automated baseline-versus-optimized experiments | `lab/run_matrix.sh`, `scenarios/`, committed `results*/**/REPORT.md` files |
| Scripted demonstration | `lab/demo.sh` performs reset, condition, evidence collection, and reporting |
| Architecture and interfaces | `docs/07_HLD.md`, `docs/08_LLD.md`, `docs/02_MODULES_AND_INTERFACES.md`, deck slide 4 |
| Reproducible setup | `SETUP.md`, `docs/01_SETUP_PC_AND_HARDWARE.md`, `scripts/test.sh` |
| Security and privacy | `docs/09_SECURITY.md`, `analysis/anonymise.py`, `.gitignore` |
| Known limitations | `README.md`, `FEATURES.md`, deck slide 10, each retained results report |

## Constraint evidence

| Constraint | Evidence |
|---|---|
| No payload decryption or storage | Classifier feature list in `docs/02_MODULES_AND_INTERFACES.md`; security controls in `docs/09_SECURITY.md` |
| Linux tc and open enforcement | `laglens/net/commands.py`, CAKE/IFB/nft command documentation in `docs/02_MODULES_AND_INTERFACES.md` |
| IPv4 and IPv6 | nftables `inet` rules, IPv6 twins in command tests, `results_s1v6/20261212/REPORT.md` |
| Rollback and no starvation | `verify.py`, safe mode, CAKE tin floors, bulk guard, S3 fairness report |
| Confidence, abstention, and correction | classifier events, `POST /api/intent/correct`, classifier and UI tests |
| Reproducible generated data | run manifests, `scenarios/*.json`, `ml/generators/`, `results/ml/report.md` |
| Separate evidence labels | `REAL_HOME_RESULTS.md`, EMULATED report headers, `EVIDENCE_VERIFICATION.md` |
| Third-party licences | `LICENSES.md` |
| Bounded and reversible changes | TTLs, decision log, `--reset`, safe mode, systemd `ExecStopPost` |

## Reviewer artifacts

| Artifact | Retained evidence |
|---|---|
| Product overview | `README.md`, `FEATURES.md` |
| REAL HOME measurements | `REAL_HOME_RESULTS.md`, N=2 per arm |
| EMULATED measurements | `results_n3/`, `results_s2ts/`, `results_s3/`, `results_f/`, `results_s1v6/`, `results/ml/` |
| Results and artifact verification | `EVIDENCE_VERIFICATION.md` |
| Round 2 presentation | `deck/LagLens_Round2.pptx`, 10 slides; `deck/LagLens_Round2_slides/`, ten 1920x1080 PNGs |
| Video presentation | `deck/LagLens_Video.pptx`, 15 slides; `video/NARRATION.md`, `video/TELEPROMPTER.md`, `video/captions.srt` |
| Repository link | `https://github.com/Umasaisrimasina/Laglens`, included in the Round 2 deck |

The PDF is not retained because the available manual export predated the final presentation rebuild.
