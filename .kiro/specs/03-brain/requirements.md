# 03 Brain (ESTIMATE / UNDERSTAND / LOCATE / EXPLAIN): requirements

1. THE estimator SHALL follow `docs/02` §5.5:
   - cut on bufferbloat (delta > threshold);
   - grow under load with low delay;
   - drift to base when idle;
   - snap down on a CUSUM change-point;
   - clamp to `[min_frac, shape_frac] × line` (never above static-CAKE rate; `min_frac <= shape_frac` validated in config).
2. WHEN a step 100→20 Mbps is replayed THE estimator SHALL converge to within 10% of 18 Mbps (90% of 20) in ≤ 5 steps, and SHALL NOT oscillate > ±10% on a flat trace.
3. THE rule classifier SHALL implement the rules in `docs/02` §5.6 and return `(cls, confidence, abstained)`.
4. THE ML classifier SHALL load `ml/models/flow_lgbm.{txt,json}` if present, abstain below the threshold, and fall back to rules if the model is missing (with a note).
5. WHEN the user corrects a flow or host THE classifier SHALL return the corrected class (`corrected=True`) until the flow ends.
6. THE rule locator SHALL implement the five rules of `docs/02` §5.7 with rolling baselines, and emit a verdict only on change.
7. THE report module SHALL produce a plain-English sentence for every verdict × outcome with real numbers and no unfilled placeholders, and advice text for PARTIAL/ADDON Wi-Fi cases ("move the TV to 5 GHz").
