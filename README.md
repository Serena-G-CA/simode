# SIMODE
**Mathematical modeling, grounded in computation.**

![SIMODE architecture](assets/architecture.svg)

SIMODE is an independent agent skill for applied mathematics and modeling competitions. It combines a structured modeling workflow with executable solvers and evidence checks. It includes an optional bounded multi-role API runtime for eight registered numerical method types; it is not a general autonomous desktop application.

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

## Start with the competition brief

```sh
python scripts/intake.py problem.pdf runs/intake --data observations.csv dictionary.xlsx
```

Pass a PDF with a text layer, DOCX, Markdown or UTF-8 text. The project contains source-located text, input hashes, a table inventory and an editable Word decision sheet. The inventory records row counts and missing cells by column position for each CSV or XLSX sheet (first row as headers). Explicit task markers are suggested for review. Bullets in an appendix or submission checklist can also match. Check the source text before choosing methods. Scanned pages need OCR separately. Add `--docx` to the forecast command to export an editable evaluation with the same held-out metrics as the JSON.

## MCM 2024 C case study

The tennis replay tests a narrow question about sequential prediction. Fit the pooled probability of the server winning the point on earlier rounds. The alternative additionally conditions on whether the current server won the previous point, resetting at each match. Both estimates use add-one smoothing. Hold out both semifinals and the final. Earlier points in each test match supply lagged observations, and training counts remain fixed.

```sh
python benchmarks/tennis.py Wimbledon_featured_matches.csv --held-out 2023-wimbledon-1601 2023-wimbledon-1602 2023-wimbledon-1701
```

Use the original CSV from the [public problem and data mirror](https://github.com/FelixYuan-YF/MCM-ICM/tree/main/%23%E5%8E%86%E5%B9%B4O%E5%A5%96%E8%AE%BA%E6%96%87/2024/problem/2024_MCM_Problem_C). The [reference scores and input checksum](benchmarks/tennis-results.json) cover 695 points. The lag feature slightly increases pooled log loss. This test measures next-point predictive value for these two models. Player effects, longer momentum windows and the remaining competition tasks require separate analyses.

### Source-linked task planning

Generate and audit a structured task plan before numerical execution. See [planning guide](references/planning.md) for commands, field mappings, dependencies and limitations.

### Named-model execution and numerical review

See [execution guide](references/execution.md) for the named LP compiler, independent primal checker and benchmark protocol.

### API runtime and additional solvers

See [runtime guide](references/runtime.md) for model configuration, bounded repair, numerical methods and contest intake replay.

The runtime now routes typed proposals to LP, MILP, quadratic optimization, beta-binomial inference, Monte Carlo pi estimation, linear ODE, OLS and TOPSIS. Forecasting remains a separate runner. Numerical checks are method-specific, not guarantees of scientific validity.

## Tabular modeling

```sh
python -m scripts.data_engine observations.csv runs/tabular --target demand --features temperature population --mode chronological
```

Explicit numeric features, train-only median imputation and scaling, mean/OLS/ridge candidates, validation-only selection and untouched final holdout. Outputs include indexed predictions, input checksum, validation metrics, baseline comparison, median-replacement sensitivity and a vector PDF diagnostic. Use IID mode only for exchangeable observations; it adds a paired bootstrap interval for held-out MAE gain. Chronological mode assumes rows are ordered by time and does not itself verify predictor availability at prediction time. This is a regression component, not a complete MCM solution.

## Decision robustness

Run `python -m scripts.scenario examples/scenario.json scenario-results.json` for weighted min-max utility ranking under seeded Dirichlet weight variation. First-place shares split ties; intervals describe the assumed weight distribution, not sampling uncertainty or calibrated outcome probabilities.

## Multi-task execution and LaTeX delivery

```sh
python -m scripts.pipeline run examples/pipeline.json runs/decision
python -m scripts.pipeline audit runs/decision
python -m scripts.paper runs/decision runs/paper --pdf
```

The ordered plan accepts regression, decision and registered solver tasks. Dependencies block downstream execution on failure; they do not transfer data automatically. Each task produces a checksummed JSON artifact. The report exporter checks the manifest and writes a LaTeX results section with explicit limitations. Optional PDF compilation requires local pdflatex and records the actual compiler outcome. This is an audited results report, not a full contest manuscript. Checksums detect inconsistent artifacts, not malicious rewriting of the entire run.
