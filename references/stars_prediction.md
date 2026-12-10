# Season-held-out elimination prediction (2026 C)

The official [contest data](https://contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/index.html) contains judges' scores and outcomes, not observed audience votes. The predictive task is conditional on the active roster, current scores, and a single recorded elimination. It complements (does not validate) retrospective LP identification.

```bash
python -m benchmarks.stars_predict 2026_MCM_Problem_C_Data.csv --output stars-prediction.json
```

The default protocol requires seasons 1–34; train 1–24, validation 25–29, test 30–34. The conditional softmax likelihood uses centered judge score, historical mean, latest score change, and within-roster rank. The score-only and history models each have four regularization candidates, selected by validation log loss; refit on development seasons and evaluate the frozen models once on test. Uniform probabilities provide a third baseline. Report log loss, multiclass Brier score (sum convention), and tie-adjusted top-1 accuracy. The output records per-week probabilities, coefficients, validation candidates, skipped weeks, and input SHA-256. No observed fan votes, rule-specific causal effects, or full-contest performance are claimed. Known roster and score timing, selective single-elimination eligibility, rule changes and recurring contestants limit interpretation.

A manual GitHub Actions replay downloads the official CSV and publishes the predictions, existing LP replay, and judge-only baseline as artifacts. It fails if download or schema validation fails; no synthetic substitution. Unit tests use synthetic data and check test-label isolation and future-score exclusion. No official-data results are asserted until a successful run is inspected.
