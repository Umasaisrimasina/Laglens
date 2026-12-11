# 03 Brain: design

- `brain/estimator.py`: `RateController(line_kbit, shape_frac, min_frac, delay_thr_ms, load_thr, dec, inc)`, `.update(achieved_kbit, rtt_ms) -> int`, `.rate`, `.state`, `.max_rate` (= shape_frac × line, the clamp ceiling); a `Cusum` helper class. Coordination: the daemon records each estimator decrease per (wan, dir) and the policy suppresses a same-direction line cut within `estimator.policy_settle_s` (docs/02 5.5, 5.11).
- `brain/classifier.py`:
  - `features(flow) -> dict` (shared with `ml/`: same function, same order);
  - `RuleClassifier.predict(flow)`;
  - `MLClassifier(model_path, abstain_below)`;
  - `Classifier(cfg)` facade with `.classify(flows)`, `.correct(flow_or_ip, cls)`.
  - Flow classes stay `UNKNOWN` until 3 samples.
- `brain/locator.py`:
  - `Baselines` (min over a 300 s window, per WAN and per device);
  - `RuleLocator(cfg)`, `.locate(sample, rates) -> Verdict`;
  - culprit station = highest tx-duration share with bitrate < 24 Mbps or retry ratio > 0.2.
- `brain/report.py`: `lag_report(verdict, action, result, names) -> str`, `advice(verdict) -> str`. Time format `HH:MM`, durations in ms, rates in Mbps.
- Contracts and success conditions: `docs/02` §5.5–5.8.
