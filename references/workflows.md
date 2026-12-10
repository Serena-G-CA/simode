# Modeling workflows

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

In the sunspot replay, the initial 199 years train the models and the next 55 select the method. On the 55 held-out years (1954–2008), autoregression achieves MAE 14.711 and persistence 25.105. The [reference outputs](../benchmarks/results/sunspots) include every forecast.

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

### Source-linked task planning

Generate and audit a structured task plan before numerical execution. See [planning guide](planning.md) for commands, field mappings, dependencies and limitations.

### Named-model execution and numerical review

See [execution guide](execution.md) for the named LP compiler, independent primal checker and benchmark protocol.

### API runtime and additional solvers

See [runtime guide](runtime.md) for model configuration, bounded repair, numerical methods and contest intake replay.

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

## Method index

| Workflow | Guide |
| --- | --- |
| Task planning and source-linked optimization | [Planning](planning.md), [Execution](execution.md) |
| Polynomial formulations, exact derivatives, units | [Formulation](formulation.md) |
| Nonlinear solving, exact checks, contest components | [Modeling extensions](modeling_extensions.md) |
| Multi-role API runtime | [Runtime](runtime.md) |
| Adaptive regression, experiment loops, compositional search | [Adaptive](adaptive.md), [Experiments](experiment.md), [Composition](compositional.md) |
| Generated code, isolation, host-side evaluation | [Code execution](code_execution.md), [Scientific execution](scientific_execution.md) |
| Source-linked model graphs and scientific solvers | [Model discovery](model_discovery.md), [Robustness and dynamics](scientific_models.md) |
| Expression discovery and biobjective LP | [Formula and Pareto](formula_pareto_benchmark.md) |
| External component evaluation | [Contest feedback](external_contest_feedback.md) |
| Workspace, contest data, manuscript outlines | [Studio](workspace.md), [C prediction](stars_prediction.md) |

The closed-loop example combines validation-selected regression and an independent LP primal/dual certificate:

```sh
python -m scripts.pipeline run examples/closed_loop.json runs/closed-loop
python -m scripts.pipeline audit runs/closed-loop
python -m scripts.contest_report runs/closed-loop examples/closed_loop_outline.json runs/manuscript --pdf
python -m scripts.pipeline run examples/modeling_expansion.json runs/expansion
```

Resume a single-writer run with `python -m scripts.pipeline run PLAN OUTPUT --resume`; plan and input hashes must match, and completed artifacts must verify. Inputs must be relative to the plan directory. Dependencies establish execution order, not data transfer. The manuscript builder includes vector plots from compatible audited artifacts. CI compiles example PDFs on Python 3.12; Studio exports LaTeX source rather than compiled PDF.

Use `model_search` with explicit chronological train and validation sizes; `adaptive_search` and `experiment_tree` additionally reserve calibration data. IID conformal coverage requires exchangeability; chronological intervals are descriptive. `forecast_search` evaluates fixed horizons separately and assumes prior observed outcomes are available at each origin. `lp_certificate` checks primal/dual residuals and the duality gap. Guidance-only method cards require independent implementation and review. `scripts.modeling_library` retrieves 30 curated cards.

## Benchmarks and scope

The [2026 catalog](../benchmarks/contest_manifest.json) links the [official problems](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/). A uses a piecewise battery model; B models continuous-flow lunar transport with assumed costs, disruption, water, emissions and deadline tradeoffs; C provides retrospective LP fan-share identification bounds (not confidence intervals or observed votes) and held-out conditional elimination prediction.

```sh
python -m examples.mcm2026_a --output battery.json
python -m benchmarks.fan_share_replay 2026_MCM_Problem_C_Data.csv --output fan-share-results.json
python -m benchmarks.stars_predict 2026_MCM_Problem_C_Data.csv --output prediction.json
python -m benchmarks.tree_sunspots
```

The C replay records input hash, coverage, skipped/infeasible weeks, identification bounds and rank-versus-percentage comparisons; the predictive replay uses development seasons to select regularization and freezes evaluation. The manual official-C workflow downloads the original CSV and archives results. No official-data performance is claimed before execution. The A/B parameters are illustrative, not empirically calibrated.

The tree sunspot replay uses a frozen legacy search policy on 55 test years and an independent CSV scorer; it does not validate the updated balanced search policy or compare external agents. Generated-code development scenarios use deterministic proposals in CI; no external model performance, complete contest solution, award prediction or independent blind agent evaluation is established. Numerical feasibility and checksum verification do not establish scientific validity. Autonomous literature verification is not implemented.

## Published external-data runs

- [2026 MCM C](https://github.com/Serena-G-CA/simode/actions/runs/48486554041): 32 held-out conditional elimination events; log loss 1.8481 vs uniform 2.2979. Not observed fan votes.
- [2023 MCM C Wordle](https://github.com/Serena-G-CA/simode/actions/runs/48487104267): 71 held-out observations, total variation 0.10945 vs baseline 0.13864; upstream single-field reference score 0.7324 vs baseline 0.9844. See [feedback](external_contest_feedback.md). Neither run constitutes full contest evaluation.
