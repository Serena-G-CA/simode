<p align="center"><img src="assets/architecture.svg" width="960" alt="SIMODE — mathematical modeling, with evidence"></p>

<h3 align="center">From open-ended problems to reproducible mathematical models.</h3>
<p align="center">
  <a href="SKILL.md">Agent skill</a> · <a href="#quickstart">Quickstart</a> · <a href="#evidence">Evidence</a> · <a href="#studio">Studio</a> · <a href="references/workflows.md">Documentation</a>
</p>
<p align="center"><a href="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml"><img src="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml/badge.svg" alt="CI"></a> &nbsp; <img src="https://img.shields.io/badge/Python-3.10%2B-344c5c?style=flat" alt="Python 3.10+"> &nbsp; <img src="https://img.shields.io/badge/Local-first-45796d?style=flat" alt="Local first"></p>

SIMODE is a local-first modeling toolkit and agent skill. It connects source-grounded formulation, numerical search, independent evaluation and reproducible reporting. The numerical core runs without a model API key; optional agent execution is explicit.

## Quickstart

```bash
git clone https://github.com/Serena-G-CA/simode.git
cd simode
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.pipeline run examples/closed_loop.json runs/demo
python -m scripts.pipeline audit runs/demo
python -m scripts.contest_report runs/demo examples/closed_loop_outline.json runs/paper
```

Add `--pdf` to compile with local pdflatex. For agent-assisted modeling, load [SKILL.md](SKILL.md) in your compatible host.

## Modeling system

| Capability | Implementation |
| :-- | :-- |
| Formulate | [Source-linked planning, units and exact derivatives](references/formulation.md) |
| Discover | [Model graphs, structural repair, validation-driven search](references/model_discovery.md) · [symbolic expressions](references/formula_pareto_benchmark.md) |
| Solve | [LP/MILP and nonlinear optimization](references/modeling_extensions.md) · [robust LP and ODE](references/scientific_models.md) · [Pareto tradeoffs](references/formula_pareto_benchmark.md) |
| Experiment | [Regression, forecasting, bounded code experiments](references/workflows.md) |
| Verify | [Residuals, certificates, held-out scoring and feedback](references/external_contest_feedback.md) |
| Deliver | [Audited artifacts, LaTeX, figures, local Studio](references/workspace.md) |

## Evidence

Published component experiments, not award predictions or head-to-head agent benchmarks.

| Data / task | Evaluation | Result |
| :-- | :-- | :-- |
| [Sunspots](benchmarks/results/sunspots) | 55 rolling test years | MAE **14.711** vs persistence 25.105 |
| [MCM 2026 C](https://github.com/Serena-G-CA/simode/actions/runs/48486554041) | 32 held-out elimination events | Log loss **1.8481** vs uniform 2.2979 |
| [MCM 2023 C](https://github.com/Serena-G-CA/simode/actions/runs/48487104267) | 71 held-out word distributions | Total variation **0.10945** vs 0.13864 |
| [MCM 2023 C · external](references/external_contest_feedback.md) | TB-MathModel single-field panel | 0.7324 vs baseline **0.9844**; disagreement recorded |

Model selection uses validation only. Real contest components do not constitute full contest submissions. See the [contest catalog](benchmarks/contest_manifest.json) and [benchmark protocol](references/external_contest_feedback.md).

## Studio

A local workspace for model search, method retrieval, manifest inspection and numeric modeling-to-manuscript exports.

```bash
python -m pip install -r requirements-studio.txt
streamlit run studio.py
```

[Workspace guide](references/workspace.md) · [Model examples](examples/)

## Project structure

```text
SKILL.md       Agent entry point
skills/        Specialized modeling workflows
scripts/       Solvers, search, execution, reporting
references/    Method contracts and documentation
benchmarks/    Replays, protocols and evaluation
examples/      Executable modeling plans
tests/         Numerical and integration tests
studio.py      Local workspace
```

```bash
python -m unittest discover -s tests -v
```

Independent implementation; see [design provenance](references/model_discovery.md) and [scientific-model scope](references/scientific_models.md). Full autonomous contest performance, general symbolic discovery and independent scientific validity remain open evaluation questions.
