# SIMODE
**Mathematical modeling, grounded in computation.**

SIMODE is an independent agent skill for applied mathematics and modeling competitions. It combines a structured modeling workflow with executable solvers and evidence checks. It is not a desktop application or a fully autonomous multi-model service yet.

## Quick start
Python 3.10+; install NumPy and SciPy with `python -m pip install -r requirements.txt`.

```sh
python scripts/solve.py examples/allocation.json result.json
python -m unittest discover -s tests -v
```

Load `SKILL.md` in a compatible agent host and supply your problem and data. The host provides language-model reasoning and any authorized literature retrieval. The numerical CLI supports linear programming (including a feasibility audit), least-squares regression with held-out evaluation, and TOPSIS with explicit benefit/cost directions. See `references/methods.md` for selection and validation guidance. Outputs include input hashes. No model API keys are required for the numerical examples.

The allocation example maximizes 3x + 2y subject to x + y ≤ 4, x ≤ 2, and nonnegative variables. Its optimum is (2, 2), with objective 10. Set `sense` to `max` or `min` (default).

## Scope
Current capabilities include solver-backed optimization and ranking, chronological forecasting, capacity scenarios and reproducible forecast reports. Competition-specific formatting, literature verification and external-model review remain in development.

Inspired by the public workflow description of [Modex](https://github.com/N-allpass/modex-mh-agent); independently implemented, no product source copied.

## Rolling forecasts

Install the requirements and run the reference experiment. The runner downloads a checksum-pinned copy of the annual sunspot series from statsmodels v0.14.4. Supply `--csv PATH` to replay offline.

```sh
python -m pip install -r requirements.txt
python benchmarks/sunspots.py runs/sunspots
python scripts/forecast.py data.csv runs/custom --time year --target demand --lag 12 --validation 24 --test 24 --pdf
```

Use a regularly spaced numeric time column and one finite target. Choose the lag and split sizes before inspecting test outcomes. Each origin reveals the previous observation and refits using expanding history. Validation MAE selects among persistence, a seasonal lag, and autoregression. Each run writes row-level predictions, metrics, an input checksum and a short LaTeX report. The optional illustrated PDF is rendered directly with Matplotlib.

In the sunspot replay, the initial 199 years train the models and the next 55 select the method. On the 55 held-out years (1954–2008), autoregression achieves MAE 14.711 and persistence 25.105. The [reference outputs](benchmarks/results/sunspots) include every forecast.

## Capacity stress tests

Run `python scripts/solve.py examples/allocation_stress.json allocation-results.json`. Named right-hand-side scenarios replace the complete capacity vector and re-solve the LP. Each feasible scenario records the change from the original objective. Infeasible scenarios retain the solver status.

## Comparing systems

For a paired forecast trial, fix the dataset, time origins, lag policy, input access, model budget and human intervention rules before execution. Reveal observations sequentially to each system. Save each prediction before revealing its target. Give a scorer the anonymous files (columns `time,prediction`) and an independent key (`time,actual`). Run `python benchmarks/compare.py key.csv A.csv B.csv`. It rejects duplicate or mismatched origins and scores MAE and RMSE. Input isolation must be enforced during collection. The sunspot replay compares mathematical models within SIMODE. A product comparison requires separately collected competitor outputs.

Modex describes a desktop workflow spanning literature, experiments, PDF/Word delivery and multi-model review on its [official site](https://www.mingheng.xin/). SIMODE's published evidence currently covers the numerical workflows above.
