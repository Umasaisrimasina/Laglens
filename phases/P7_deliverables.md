# P7 · Deliverables: spec 08 (Fri 12 Dec, evening, ~1.5 h AI + ~2 h polish)

**Goal:** setup guide, licences, architecture diagram and deck v1, all traceable to `results/`.

## Ready first
- P6 done.
- `REPORT.md` final.
- Charts made.
- Video clips saved.

## Requirements (spec 08, Req 1–6)
- R7.1 `SETUP.md`: prerequisites, **exact versions** (from the manifests/HANDOFF), commands, configuration, verification, and the "Emulation model and limits" section.
- R7.2 `LICENSES.md`: every tool, library and dataset.
- R7.3 Architecture diagram: the six layers (device, edge, network, data, analytics, UI), black/grey, PNG + SVG.
- R7.4 `deck/LagLens_Round2.pptx`: 10 slides per `docs/05` §1 from the template; every number carries a label and N; student roll numbers are intentionally absent from presentation outputs.
- R7.5 `docs/06_DELIVERABLES_CHECKLIST.md`: no blank rows.

## Steps
1. New chat → prompt. Wave A (SETUP, LICENSES, diagram) in parallel → B (deck) → C (checklist).
2. You polish the deck by hand (D9): wording, spacing, pictures from the setup.
3. One review pass with the **strongest model**: "check every number on the slides against `REPORT.md`, and the security doc against the code".

## Kiro prompt
```
Phase P7. Read INDEX.md, HANDOFF.md (top), .kiro/specs/08-deliverables/*, docs/05 §1, docs/07_HLD.md,
results/<date>/REPORT.md. Run Wave A in parallel (SETUP.md, LICENSES.md, architecture diagram), then
build the deck from deck/Teliport S4_Submission Template.pptx with python-pptx. Never invent numbers:
every figure must come from REPORT.md with its label and N.
```

## Exit checklist
- [ ] R7.1–R7.5
- [ ] tag `p7-done`
