# Adaptive regression

Use a pipeline task of kind `adaptive_search` with a CSV path, target, unique predictors, and integer train, validation and calibration row counts. Remaining rows form the test set. Optional mode is chronological (default) or iid, seed defaults to 42, and coverage to 0.9.

Training selects the preprocessing parameters; validation selects one of ten fixed candidates; the selected model is refitted on training plus validation; calibration determines the absolute residual order statistic; test outcomes are used only for reporting. IID split conformal requires exchangeable observations. Time-dependent data do not have this guarantee. The candidate list is intentionally bounded to 5000 rows and 40 predictors; interactions are limited to 12 predictors. Failed validation candidates are recorded, not assigned fabricated scores.

The pipeline produces a checksummed result with split indices, predictions, intervals, observed coverage, and comparison with a mean baseline. Manuscript plots visualize intervals. This is a tabular regression component, not an autonomous contest solution.
