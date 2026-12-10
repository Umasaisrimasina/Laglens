# 07 ML (AI vs baseline): requirements

1. `ml/generators/` SHALL produce labelled lab sessions per class (`docs/04` §5), with half of voice/game sessions on random ports.
2. `ml/record_flows.py` SHALL write feature rows using **the same `features()` function** as the classifier (`docs/02` §8 columns).
3. `ml/train_classifier.py` SHALL split by session, train LightGBM, choose the abstain threshold on validation, and save `ml/models/flow_lgbm.{txt,json}`.
4. THE classifier SHALL be rules (the baseline) plus LightGBM (D7); THE evaluation SHALL report macro-F1, per-class F1, abstain rate and ms/prediction for **rules vs LightGBM** on held-out sessions → `results/ml/report.md`, honestly, even if ML ≤ rules.
5. ☆ THE system MAY train an MLLocator on fault-bench logs and compare it with RuleLocator (F1, time to verdict).
