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

### MCM 2024 · Problem C

A sequential tennis-point prediction replay covers 695 held-out points across the semifinals and final. Adding the previous-point feature slightly worsens pooled log loss. [Results and input checksum](benchmarks/tennis-results.json).

These are component-level experiments, not full competition submissions or head-to-head agent benchmarks.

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

The pipeline supports `forecast_search`: direct multi-horizon rolling-origin predictions with validation-only lag selection. Manuscripts include vector prediction figures when compatible audited artifacts are available. CI requests a real PDF compilation on Python 3.12. For the existing MCM tennis component, the [frozen manifest](benchmarks/tennis_manifest.json) identifies the required original data checksum and held-out matches; run `python -m benchmarks.contest_replay benchmarks/tennis_manifest.json DATA_ROOT`. The original data are not bundled.
