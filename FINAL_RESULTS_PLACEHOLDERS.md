# Final REAL HOME result placeholders

This is the canonical template for the corrected real-home rerun. These tokens are intentionally unresolved. Do not replace any token with a prediction, target, value from the inconclusive 13 December run, or a value copied from an EMULATED result.

## Validity gate

Fill these placeholders only when all of the following are true:

- Both `none` and `laglens` arms have nonzero measured WAN goodput.
- Saved routing evidence proves that client traffic traversed the gateway and used the intended WAN.
- The gateway status and the required gate status are recorded in the source evidence.
- `summary.json` and `REPORT.md` exist, agree on the values below, identify the run date and N per arm, and label the result `REAL HOME`.
- The source is `results/20261213/real_home_quick/summary.json` plus `REPORT.md`, or a new dated rerun path supplied by Uma.

If any condition fails, leave every token unresolved and keep the active wording that the previous run was inconclusive because every run reported 0.0 Mbps goodput. Unresolved REAL-result tokens block submission.

## Canonical fields

| Field | Placeholder | Source requirement |
|---|---|---|
| Result validity | `{{REAL_VALIDITY}}` | `VALID` only after every validity gate above passes |
| Exact result label | `{{REAL_LABEL}}` | Must be exactly `REAL HOME` |
| Run date | `{{REAL_DATE}}` | ISO date from the result path or manifest |
| N per arm | `{{REAL_N}}` | Completed, valid runs in each of `none` and `laglens`; do not count failed attempts |
| None idle RTT median | `{{REAL_NONE_IDLE_MED_MS}}` | `summary.json`, milliseconds |
| LagLens idle RTT median | `{{REAL_LAGLENS_IDLE_MED_MS}}` | `summary.json`, milliseconds |
| None load RTT p95 | `{{REAL_NONE_LOAD_P95_MS}}` | `summary.json`, milliseconds |
| LagLens load RTT p95 | `{{REAL_LAGLENS_LOAD_P95_MS}}` | `summary.json`, milliseconds |
| None added p95 median | `{{REAL_NONE_ADDED_P95_MED_MS}}` | `REPORT.md`, milliseconds |
| None added p95 minimum | `{{REAL_NONE_ADDED_P95_MIN_MS}}` | `REPORT.md`, milliseconds |
| None added p95 maximum | `{{REAL_NONE_ADDED_P95_MAX_MS}}` | `REPORT.md`, milliseconds |
| LagLens added p95 median | `{{REAL_LAGLENS_ADDED_P95_MED_MS}}` | `REPORT.md`, milliseconds |
| LagLens added p95 minimum | `{{REAL_LAGLENS_ADDED_P95_MIN_MS}}` | `REPORT.md`, milliseconds |
| LagLens added p95 maximum | `{{REAL_LAGLENS_ADDED_P95_MAX_MS}}` | `REPORT.md`, milliseconds |
| None goodput median | `{{REAL_NONE_GOODPUT_MED_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| None goodput minimum | `{{REAL_NONE_GOODPUT_MIN_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| None goodput maximum | `{{REAL_NONE_GOODPUT_MAX_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| LagLens goodput median | `{{REAL_LAGLENS_GOODPUT_MED_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| LagLens goodput minimum | `{{REAL_LAGLENS_GOODPUT_MIN_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| LagLens goodput maximum | `{{REAL_LAGLENS_GOODPUT_MAX_MBPS}}` | `REPORT.md`, Mbps; must be greater than zero |
| None loss | `{{REAL_NONE_LOSS_PCT}}` | `summary.json` or `REPORT.md`, percent, using the same aggregation as the report |
| LagLens loss | `{{REAL_LAGLENS_LOSS_PCT}}` | `summary.json` or `REPORT.md`, percent, using the same aggregation as the report |
| Gateway status | `{{REAL_GATEWAY_STATUS}}` | Saved setup/routing evidence, including the client path through the gateway |
| Gate status | `{{REAL_GATE_STATUS}}` | Saved gate output; use its exact PASS/FAIL wording |
| Machine-readable source | `{{REAL_SUMMARY_PATH}}` | Repo-relative path to the verified `summary.json` |
| Report source | `{{REAL_REPORT_PATH}}` | Repo-relative path to the verified `REPORT.md` |

## Final comparison text template

`{{REAL_LABEL}}, {{REAL_DATE}}, N={{REAL_N}} per arm. Added latency p95 median [min to max]: none {{REAL_NONE_ADDED_P95_MED_MS}} [{{REAL_NONE_ADDED_P95_MIN_MS}} to {{REAL_NONE_ADDED_P95_MAX_MS}}] ms; LagLens {{REAL_LAGLENS_ADDED_P95_MED_MS}} [{{REAL_LAGLENS_ADDED_P95_MIN_MS}} to {{REAL_LAGLENS_ADDED_P95_MAX_MS}}] ms. Goodput median [min to max]: none {{REAL_NONE_GOODPUT_MED_MBPS}} [{{REAL_NONE_GOODPUT_MIN_MBPS}} to {{REAL_NONE_GOODPUT_MAX_MBPS}}] Mbps; LagLens {{REAL_LAGLENS_GOODPUT_MED_MBPS}} [{{REAL_LAGLENS_GOODPUT_MIN_MBPS}} to {{REAL_LAGLENS_GOODPUT_MAX_MBPS}}] Mbps. Loss: none {{REAL_NONE_LOSS_PCT}}%; LagLens {{REAL_LAGLENS_LOSS_PCT}}%. Gateway: {{REAL_GATEWAY_STATUS}}. Gate: {{REAL_GATE_STATUS}}. Sources: {{REAL_SUMMARY_PATH}}; {{REAL_REPORT_PATH}}.`

## Replacement and export gate

1. Read the verified `summary.json`, `REPORT.md`, and routing/gate evidence. Confirm both arms have nonzero WAN goodput.
2. Replace each token consistently in this file and every submission-facing file. Do not change any existing EMULATED value.
3. Show every unresolved placeholder before export:

   ```bash
   git grep -n -E '\{\{REAL_' -- '*.md' '*.py'
   ```

4. Stop if the command prints any line. Unresolved tokens block deck, PDF, and video export.
5. Rebuild only the PPTX with `python3 deck/tools/build_deck.py`, confirm it still has 10 slides, inspect slide 7 for fit, and then manually re-export `deck/LagLens_Round2.pdf`. The PDF is not built by the script.
6. Activate the optional narration and teleprompter paragraph only after all validity gates pass. Update captions separately only after the spoken line is final.
