<h1 align="center">SIMODE</h1>
<p align="center"><strong>Mathematical modeling, grounded in computation.</strong></p>
<p align="center">
  <a href="SKILL.md">Agent skill</a> · <a href="references/workflows.md">User guide</a> · <a href="benchmarks">Benchmarks</a> · <a href="examples">Examples</a>
</p>
<p align="center"><a href="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml"><img src="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml/badge.svg" alt="Tests"></a></p>

SIMODE is a mathematical modeling toolkit and agent skill for applied mathematics and MCM/ICM-style problems. It connects problem formulation, numerical execution and reproducible reporting through typed specifications and explicit evidence checks.

<p align="center"><img src="assets/architecture.svg" width="960" alt="SIMODE modeling architecture"></p>

## Getting started

Requires Python 3.10+. The numerical examples run locally without model API keys.

```bash
git clone https://github.com/Serena-G-CA/simode.git
cd simode
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/solve.py examples/allocation.json result.json
```

The allocation example maximizes 3x + 2y under capacity constraints. The optimal allocation is (2, 2), with objective 10.

For agent-assisted modeling, load [SKILL.md](SKILL.md) in a compatible host. The optional [API runtime](references/runtime.md) requires a configured model endpoint.

## Modeling workflows

| Task | Implementation |
| --- | --- |
| Problem intake | PDF, DOCX and text; CSV/XLSX inventory; source-linked planning |
| Optimization | LP, MILP, quadratic optimization; feasibility checks and capacity scenarios |
| Statistical modeling | OLS, ridge, held-out evaluation, beta-binomial inference |
| Forecasting | Rolling-origin evaluation with persistence, seasonal lag and autoregression |
| Decision analysis | TOPSIS and seeded weight-sensitivity analysis |
| Simulation | Linear ODE and Monte Carlo pi estimation |
| Delivery | Checksummed JSON, forecast PDF/Word, audited LaTeX results sections |

See the [workflow guide](references/workflows.md) for commands, assumptions and input formats.

## Reproducible evidence

### Rolling-origin forecast

| Method | Held-out MAE (lower is better) |
| --- | ---: |
| Persistence | 25.105 |
| Autoregression | 14.711 |

Annual sunspot series, 55 held-out years (1954–2008). Model selection uses a separate validation period. [Reference predictions and metrics](benchmarks/results/sunspots).

### MCM 2026 · Modeling examples

The [official 2026 problems](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/) are the current contest reference.

| Problem | Example | Evidence |
| --- | --- | --- |
| A · Smartphone battery drain | [Continuous charge model](examples/mcm2026_a.py) | Illustrative constant-power scenarios |
| C · Data With The Stars | [Judge-score elimination baseline](benchmarks/stars.py) | Requires original CSV; no measured result published |

```bash
python -m examples.mcm2026_a --output battery.json
# Download the official Problem C CSV from COMAP first.
python -m benchmarks.stars 2026_MCM_Problem_C_Data.csv --output stars.json
```

These are component examples, not full competition submissions or head-to-head agent benchmarks.

## Audited execution

```bash
python -m scripts.pipeline run examples/pipeline.json runs/decision
python -m scripts.pipeline audit runs/decision
python -m scripts.paper runs/decision runs/paper --pdf
```

Tasks produce individual artifacts and a checksummed manifest. Failed dependencies block downstream tasks. PDF compilation requires local pdflatex.

## Documentation

| Guide | Purpose |
| --- | --- |
| [Methods](references/methods.md) | Method selection and validation |
| [Planning](references/planning.md) | Source-linked task decomposition |
| [Execution](references/execution.md) | Named LP compiler and numerical review |
| [Runtime](references/runtime.md) | Model configuration and bounded repair |
| [Workflows](references/workflows.md) | Detailed examples and limitations |

## Development

```bash
python -m unittest discover -s tests -v
```

SIMODE is an independent implementation inspired by the public workflow description of [Modex](https://github.com/N-allpass/modex-mh-agent). Full contest scoring, autonomous literature verification and a desktop workbench remain outside the demonstrated scope. Numerical checks do not establish scientific validity.


## Modeling workspace

Run a local interactive regression search and inspect run manifests with [SIMODE Studio](studio.py). See the [workspace guide](references/workspace.md) for installation, frozen contest-component replay, and evidence-linked manuscript drafts. These additions do not establish full autonomous contest performance.

### Reproducible modeling-to-manuscript example

```bash
python -m scripts.pipeline run examples/closed_loop.json runs/closed-loop
python -m scripts.pipeline audit runs/closed-loop
python -m scripts.contest_report runs/closed-loop examples/closed_loop_outline.json runs/manuscript --pdf
```

The synthetic example connects validation-driven regression and a separate LP with a floating-point primal/dual optimality certificate to an evidence-linked manuscript. PDF compilation requires pdflatex. It does not constitute a complete MCM contest solution.

### Forecasting and publication checks

The pipeline supports `forecast_search`: direct multi-horizon rolling-origin predictions with validation-only lag selection. Manuscripts include vector prediction figures when compatible audited artifacts are available. CI requests a real PDF compilation on Python 3.12. The current contest catalog is [MCM/ICM 2026](benchmarks/contest_manifest.json).

### Adaptive regression

The `adaptive_search` pipeline task adds bounded candidate selection (linear, ridge, polynomial, feature interactions, robust Huber regression and nearest neighbors), train-only missing-value handling, and a separate calibration split. The held-out test is not used for model selection or calibration. IID intervals require exchangeability; chronological intervals are descriptive. See [the configuration guide](references/adaptive.md).

### Experiment loop

Run budgeted candidate experiments with validation feedback, rejected-proposal logging, and a sealed calibration/test split. The default is a fixed offline schedule; optional external model proposals use only validation summaries. See [experiment guide](references/experiment.md).

### Restartable runs and MCM A component

`python -m scripts.pipeline run PLAN OUTPUT --resume` reuses checksum-verified completed tasks, provided plan and input hashes match. Runs are single-writer; do not resume concurrently. Inputs must be within the plan directory. The [2026 A example plan](examples/mcm2026_a_plan.json) adds piecewise load, capacity health, efficiency and sensitivity, with an evidence-linked manuscript. Assumed parameters are not empirical measurements.

### Structured nonlinear models and scientific checks

```bash
python -m scripts.pipeline run examples/modeling_expansion.json runs/expansion
python -m scripts.pipeline audit runs/expansion
```

The pipeline now accepts bounded polynomial objectives and constraints, exact rational polynomial identity checks, and finite-grid counterexample search. The latter explicitly returns inconclusive if no witness is found. Multistart nonlinear optimization checks residuals but does not prove global optimality.

The 2026 B component compares continuous-flow elevator, rocket and hybrid scenarios, disruptions, water and emissions. Input costs, effective throughput and emissions are assumptions. The 2026 C component calculates LP identification bounds for fan shares in single-elimination percentage-rule weeks. It does not recover actual votes. The bundled score example is illustrative, not a full official-data evaluation. Studio can run and inspect these built-in examples.

See [modeling extensions](references/modeling_extensions.md) for the schema and limitations.

For original C data, the percentage-rule replay accepts the official CSV without redistributing it:

```bash
python -m benchmarks.fan_share_replay 2026_MCM_Problem_C_Data.csv --output fan-share-results.json
```

The result includes input hash, seasonal coverage, skipped and infeasible weeks, per-contestant identification bounds and rank-versus-percentage comparisons. No official-data performance is claimed until the original file is actually evaluated. The bounded multi-role agent can now also propose typed nonlinear optimization models.

The lunar scenario also reports deadline-constrained minimum-cost and minimum-emissions allocations under the assumed continuous capacities. Studio supports editing bounded JSON plans, auditing results and exporting a ZIP containing run artifacts and a LaTeX manuscript draft. CI compiles the bundled expansion manuscript; the interactive export contains source only.

## Compositional modeling and independent scoring

Retrieve 30 curated method cards with prerequisites, checks and implementation status:

```bash
python -m scripts.modeling_library "nonlinear regression with interactions"
```

The `experiment_tree` pipeline task explores typed feature compositions with validation-guided branching, bounded evaluation budgets and separate calibration/test splits. It supports optional external proposals without arbitrary code execution. A separate CSV scorer checks exact prediction IDs and frozen answer-key hashes for controlled comparisons. See [the guide](references/compositional.md). External agent benchmark results are not yet available.

Replay a fixed real-data component comparison (tree, persistence, ridge) on the bundled public-domain sunspot series:

```bash
python -m benchmarks.tree_sunspots
```

The independent scorer evaluates 55 rolling one-step forecasts (1954–2008). No test outcomes guide model selection. This is not an external agent leaderboard.

The default compositional search now seeds a linear path and balances expansion across promising nodes. The original sunspot benchmark uses the frozen legacy search policy; it is not a fresh held-out test of the updated policy. Studio exposes the method library and compositional model search, including evaluation budgets, ancestry and validation loss. See [compositional modeling](references/compositional.md).

## Generated-code experiments

The optional [Docker code loop](references/code_execution.md) shares one proposal, scoring and frozen-selection implementation for regression and [scientific experiments](references/scientific_execution.md): SOC dynamics, constrained allocation, stochastic simulation and conditional elimination statistics. A trusted local Docker image is required; no host-code fallback. The 2026 A/B scenarios use illustrative parameters, and C requires official data. No full-contest or external agent performance claim.

### Season-held-out elimination prediction (2026 C)

The [predictive replay](references/stars_prediction.md) fits conditional elimination probabilities, chooses regularization on development seasons, and freezes held-out evaluation. It complements the retrospective fan-share identification module. A manual workflow downloads the official CSV and archives the numerical results; no real-data scores are claimed before successful execution.

### Source-linked mathematical formulation

The [formulation compiler](references/formulation.md) checks polynomial dimensions and source-quote presence, derives exact rational gradients, Hessians and constraint Jacobians, and runs bounded numerical optimization. Optional builder feedback repairs rejected formulations; local feasibility is not proof of global optimality or source fidelity.
