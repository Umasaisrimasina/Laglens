# 07 ML: design

- `ml/generators/{voice,game,video,bulk,best_effort}.sh`, run in lab namespaces via the scenario runner (env `lab`).
- `ml/record_flows.py --config --label --session --minutes` uses `Collector` + `features()`.
- `ml/train_classifier.py`:
  - group split by `session_id` (sklearn `GroupShuffleSplit`);
  - `LGBMClassifier(n_estimators=200, num_leaves=31)`;
  - abstain threshold = the lowest probability giving ≥ 95% precision on validation.
- `ml/evaluate.py`: confusion matrices; the rules baseline uses the same rows.
- Data under `ml/data/` (raw is git-ignored; the small CSV is committed if < 5 MB).
