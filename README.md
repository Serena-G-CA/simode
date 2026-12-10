<h1 align="center">SIMODE</h1>
<p align="center"><strong>Mathematical modeling, grounded in computation.</strong></p>
<p align="center">
  <a href="SKILL.md">Skill</a> · <a href="references/workflows.md">Guide</a> · <a href="benchmarks">Benchmarks</a> · <a href="examples">Examples</a>
</p>
<p align="center"><a href="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml"><img src="https://github.com/Serena-G-CA/simode/actions/workflows/test.yml/badge.svg" alt="Tests"></a></p>

SIMODE connects mathematical formulation, numerical experiments, independent validation and evidence-linked manuscripts. Use it as a local Python toolkit or a skill in a compatible agent host.

<p align="center"><img src="assets/architecture.svg" width="960" alt="SIMODE modeling architecture"></p>

## Quick start

Python 3.10+. Local numerical workflows require no model API key.

```bash
git clone https://github.com/Serena-G-CA/simode.git
cd simode
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.pipeline run examples/closed_loop.json runs/demo
python -m scripts.pipeline audit runs/demo
python -m scripts.contest_report runs/demo examples/closed_loop_outline.json runs/paper
```

Add `--pdf` to compile with local pdflatex. For agent-assisted modeling, load [SKILL.md](SKILL.md).

## Capabilities

| Layer | Implementation |
| --- | --- |
| Formulation | Source-linked planning, typed polynomial models, units, exact derivatives |
| Modeling | LP/MILP, nonlinear optimization, regression, forecasting, ODE, simulation, decision analysis |
| Experiments | Validation-guided feature search, bounded repair, isolated generated code |
| Verification | Residuals, LP certificates, counterexamples, calibration, frozen holdouts |
| Delivery | Audited JSON, LaTeX manuscripts, vector figures, optional PDF/Word |

[Workflow guide](references/workflows.md) · [Scientific execution](references/scientific_execution.md) · [Studio](references/workspace.md)

## Evidence

| Benchmark | Result or scope |
| --- | --- |
| [Sunspots](benchmarks/results/sunspots) | 55 test years; autoregression MAE 14.711 vs persistence 25.105 |
| [MCM/ICM 2026](benchmarks/contest_manifest.json) | A/B illustrative component models; C official-data evaluation interface |

See [benchmark scope](references/workflows.md#benchmarks-and-scope). Full autonomous contest performance is not established.

## Repository

```text
SKILL.md       Agent entry point
scripts/       Formulation, solvers, experiments, reporting
references/    Method and workflow documentation
benchmarks/    Protocols, fixtures and scores
examples/      Executable modeling plans
tests/         Regression and integration tests
studio.py      Optional local workspace
```

```bash
python -m unittest discover -s tests -v
```

Independent implementation inspired by the public workflow description of [Modex](https://github.com/N-allpass/modex-mh-agent).
