# 03 Brain: tasks (depends on 01; can run in parallel with 02)

Wave A (parallel): 1, 2, 4, 6. Wave B: 3, 5.

- [ ] 1. [hard] `brain/estimator.py` + tests (synthetic step trace, flat trace, lost probe). _Req 1, 2_
- [ ] 2. `brain/classifier.py`: `features()` + RuleClassifier + tests (fixture conntrack flow → voice; bulk; video; abstain path). _Req 3_
- [ ] 3. MLClassifier wrapper + correction + tests (missing model → rules; correction sticky). Use a tiny fake model object, not real LightGBM. _Req 4, 5_
- [ ] 4. `brain/locator.py` RuleLocator + table-driven tests, one synthetic Sample per verdict kind. _Req 6_
- [ ] 5. Locator: emit only on change + confidence + evidence + tests. _Req 6_
- [ ] 6. `brain/report.py` + tests over all verdict × outcome combinations (no "{" left in the output). _Req 7_
