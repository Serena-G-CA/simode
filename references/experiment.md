# Budgeted experiment loop

```sh
python -m scripts.experiment examples/demand_synthetic.csv experiments.json --target demand --features period capacity --train 20 --validation 10 --calibration 10 --budget 8
```

A mean baseline and up to thirteen fixed typed model configurations are available. Each proposal consumes an attempt, even if invalid, repeated, or failed. Only validation MAE determines selection; the selected model is refit before separate calibration and test evaluation. The offline mode tries a deterministic grid. With explicit `--agent`, a configured builder receives candidate options and aggregate validation history, not raw rows or test labels. This can still reveal sensitive aggregate information. The budget limits proposals, not provider retries, tokens, or dollars. No generated Python is executed. If all proposals fail, the result transparently reports the mean baseline and zero evaluated candidates.

Pipeline kind `experiment` uses the same offline engine. Required fields: csv, target, features, train, validation, calibration; optional budget and coverage. Chronological residual intervals are descriptive, not guaranteed coverage. This is a bounded tabular modeling loop, not general code synthesis or a full contest solution.
