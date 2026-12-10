---
name: simode
description: Solve mathematical modeling problems with auditable data, executable numerical models, independent validation and reproducible reports. Use for modeling competitions, applied mathematics, forecasting, optimization and decision analysis.
---
# SIMODE
1. Read the problem and supplied data. Record each subproblem, units, objective, constraints, missing inputs and applicable competition AI rules. Do not assume permission to automate competition submissions.
2. Read references/methods.md. Compare a simple baseline with a justified alternative; record assumptions and failure modes before fitting.
3. Freeze a validation protocol before tuning. Use chronological splits for forecasting and group splits for clustered observations. Never use test data for selection.
4. Use scripts/solve.py for supported numerical tasks; for other tasks implement a reviewed solver locally. Never execute untrusted code or silently fabricate data.
5. Verify feasibility, numerical tolerances, sensitivity, baseline comparisons and uncertainty. Record actual outputs, hashes and solver status. Failed checks block claims.
6. Have a separate reviewer inspect assumptions, code and evidence. If no independent model is available, label review as self-review. Resolve each objection with evidence or flag it unresolved.
7. Write a report with problem, assumptions, notation, derivation, results, limitations and reproducibility instructions. Only cite sources actually retrieved and checked. Do not claim awards or successful TeX compilation without evidence.
8. Deliver source, data provenance, machine-readable results and report. Keep private datasets and credentials out of Git.

For a regularly sampled univariate series, freeze the numeric time column, target, lag and holdout sizes, then run scripts/forecast.py as documented in README.md. Review predictions.csv and compare the selected model with persistence before writing a forecast claim. For LP capacity assumptions, use the named scenarios in examples/allocation_stress.json and report each infeasible case separately.

Start a supplied contest brief with scripts/intake.py. Check each candidate against its source page or block, separate submission instructions from modeling questions, and inspect missing data before filling decisions.docx. Use --docx with scripts/forecast.py for an editable results section.

For explicit task proposals, run `python -m scripts.plan propose` and review every excerpt against the full brief. Fill the plan and run `python -m scripts.plan audit` before execution. See references/planning.md. Readiness never means a solved task.

For named linear programs, translate source constraints into examples/named_lp.json format, then run python -m scripts.engine. Treat failed review as blocked and preserve each revision. See references/execution.md.

Use the bounded API runtime and extended solvers described in references/runtime.md. Obtain consent before transmitting private problem data to external models. Treat model review as advisory.

For numeric tabular regression use `scripts.data_engine` with explicit predictors and a frozen split policy. For decision robustness use `scripts.scenario` with explicit benefit/cost directions and justified weight uncertainty. For multiple computational tasks, freeze an ordered JSON plan and run `python -m scripts.pipeline run PLAN OUTPUT`. Dependencies enforce execution order and failure propagation, not automatic data transfer. Run `python -m scripts.pipeline audit OUTPUT` before delivering a results report using `python -m scripts.paper OUTPUT PAPER_DIR`. Inspect assumptions and all blocked tasks; a checksum audit is not proof of scientific correctness.

For bounded numeric model selection use pipeline kind `model_search` with explicit chronological train and validation sizes. For a named continuous LP use `lp_certificate` to check primal/dual residuals and duality gap. See examples/closed_loop.json. Generate an evidence-linked draft with `python -m scripts.contest_report RUN OUTLINE OUTPUT --pdf`; verify delivery.json and independently review mathematical interpretation.

Use pipeline kind `forecast_search` for explicit numeric time and target columns, chronological training and validation sizes, and fixed horizons/lags. Report each horizon separately; rolling predictions assume preceding outcomes are available. Do not tune on the test results. Manuscript prediction figures are generated from audited artifacts.

For iterative tabular experiments use `scripts.experiment` or pipeline kind `experiment`. Freeze budget and chronological splits before evaluation. Optional `--agent` sends only validation summaries and candidate choices to the configured builder; obtain consent first. Test outcomes never guide proposals. See references/experiment.md.

For nonlinear objectives and constraints, use the typed polynomial specification in references/modeling_extensions.md; never evaluate model-generated Python. Use exact rational identity checks and bounded counterexample searches to distinguish proofs, refutations and inconclusive checks. The lunar and fan-vote components are partial MCM 2026 models, not full contest submissions.

For the official MCM 2026 C data, use `python -m benchmarks.fan_share_replay INPUT.csv --output RESULTS.json` or pipeline kind `fan_dataset` with a plan-relative CSV. Distinguish conditional elimination consistency from held-out prediction and identification intervals from statistical confidence intervals.

Retrieve candidate method cards with `python -m scripts.modeling_library "PROBLEM SUMMARY"`; verify prerequisites against the source. Use `experiment_tree` for bounded feature composition and validation-guided branching. Keep answer keys outside the agent workspace and score predictions with `benchmarks.heldout`. See references/compositional.md. Guidance-only cards need independently implemented and reviewed methods.

For unsupported numeric methods, the optional Docker code loop in references/code_execution.md and references/scientific_execution.md can propose and repair regression, SOC dynamics, constrained allocation, stochastic simulation and conditional statistical models. Require explicit user consent, a trusted disposable execution environment, and frozen data splits. Never execute generated code on the host. Inspect source and test protocol before citing results.

For bounded polynomial formulations with explicit units and provenance, use scripts.formulation as described in references/formulation.md. Inspect exact derivatives and dimension checks, and repair structural inconsistencies within a fixed budget. Do not mistake quote presence or local feasibility for scientific validation.
