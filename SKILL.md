---
name: simode
description: Solve mathematical modeling problems with auditable data, executable numerical models, independent validation and reproducible reports. Use for modeling competitions, applied mathematics, forecasting, optimization and decision analysis.
---
# SIMODE

## Workflow
1. Read the problem and data. Record subproblems, units, objectives, constraints, missing inputs and applicable competition AI rules. Review extracted source excerpts and separate submission instructions from modeling tasks.
2. Compare a simple baseline with a justified alternative. Record assumptions and failure modes; verify method prerequisites.
3. Freeze validation, calibration and test protocols before tuning. Use time splits for forecasting and group splits for clustered data. Never select on test outcomes.
4. Prefer typed solvers; use reviewed local implementations for unsupported methods. Generated code requires explicit consent and trusted disposable Docker isolation, never host execution. Obtain consent before sending private information to external models.
5. Check feasibility, tolerances, sensitivity, uncertainty and baseline comparisons. Distinguish exact proof, counterexample, inconclusive checks, local feasibility and global optimality. Failed checks block claims.
6. Independently review assumptions, code, sources and evidence; label self-review if no separate reviewer is available. Resolve objections or record them.
7. Audit the run and write assumptions, notation, derivations, results, limitations and reproducibility. Cite only retrieved, verified sources; never invent data, awards or compilation success.
8. Deliver source, provenance, machine-readable results and manuscript. Keep credentials, private data and held-out answer keys out of Git and the agent workspace.

## Tool selection

| Task | Entry point |
| --- | --- |
| Intake and planning | `scripts.intake`, `scripts.plan` · [planning](references/planning.md) |
| Model choice | `scripts.modeling_library` · [methods](references/methods.md) |
| Typed solvers | `scripts.solve`, `scripts.engine`, `scripts.runtime` · [execution](references/execution.md), [runtime](references/runtime.md) |
| Mathematical formulation | `scripts.formulation`, `scripts.reasoning` · [formulation](references/formulation.md), [extensions](references/modeling_extensions.md) |
| Regression and forecasting | `scripts.data_engine`, `scripts.forecast`, `scripts.forecast_search` · [workflows](references/workflows.md) |
| Model search | `model_search`, `adaptive_search`, `experiment`, `experiment_tree` pipeline kinds · [adaptive](references/adaptive.md), [experiments](references/experiment.md), [composition](references/compositional.md) |
| Structured model discovery | [Model discovery skill](skills/model-discovery/SKILL.md) · [graph contract](references/model_discovery.md), [scientific models](references/scientific_models.md) |
| Formula discovery and tradeoffs | [Formula discovery skill](skills/formula-discovery/SKILL.md) · [symbolic search and Pareto LP](references/formula_pareto_benchmark.md) |
| External evaluation | [Contest feedback](references/external_contest_feedback.md) · frozen outputs, upstream scorer, disagreement diagnostics |
| Generated experiments | `scripts.code_agent`, `scripts.scientific_agent` · [isolation](references/code_execution.md), [scientific execution](references/scientific_execution.md) |
| Contest replay | `benchmarks.fan_share_replay`, `benchmarks.stars_predict` · [2026 C](references/stars_prediction.md) |
| Audited delivery | `scripts.pipeline`, `scripts.paper`, `scripts.contest_report` · [workflows](references/workflows.md), [workspace](references/workspace.md) |

```bash
python -m scripts.pipeline run PLAN OUTPUT
python -m scripts.pipeline audit OUTPUT
python -m scripts.contest_report OUTPUT OUTLINE PAPER_DIR --pdf
```

Read the relevant linked method guide before executing. See [workflow index](references/workflows.md) for commands, inputs, caveats and benchmark scope.
