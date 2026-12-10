# Formula discovery, tradeoffs and contest evidence

Design references: [PySR skill](https://github.com/astroautomata/PySR/blob/master/skills/pysr/SKILL.md) and [PySR model selection](https://pysr.ai/api) (expression trees and accuracy/complexity tradeoffs); [pymoo multiobjective decision making](https://pymoo.org/mcdm/index.html) (nondominance); [TB-MathModel](https://github.com/wxj630/terminal-bench-math-modeling) (separate verifiers and explicit scoring scope). Original implementation, no upstream code copied, no new dependencies.

## Formula discovery
Input JSON: X (row-major numeric matrix), y (target vector), train, validation (counts; remaining rows held out), optional budget, max_nodes, beam, relative_slack. Each expression is a recursive operator tree, fitted as intercept + coefficient times the expression, with explicit complexity and validation MAE. Choose the simplest near-best candidate on the empirical Pareto frontier. No test fitting or retries; invalid domains fail rather than use protected arithmetic. This small deterministic search is not the full PySR evolutionary engine, and a fitted formula does not prove a physical mechanism.

## Biobjective LP
Input JSON: variables, bounds, named linear constraints as in the existing LP compiler, objectives (two objects with sense and coefficients), steps. Lexicographic endpoint solves and epsilon-constraint samples use the existing floating-point primal/dual certificate, report nondominated sampled solutions in original objective directions. No general nonlinear/MILP frontier guarantee or automatic preference choice.

```bash
python -m scripts.discovery_cli symbolic formula.json formula-result.json
python -m scripts.discovery_cli pareto tradeoff.json tradeoff-result.json
python -m unittest discover -s tests -p 'test_symbolic_pareto.py' -v
```

## Real contest component
Download the original 2026 MCM C CSV from COMAP; run `python -m benchmarks.contest_score official.csv results/official-c`. The existing season-frozen models export label-free probability submissions; a separate scorer recomputes metrics from official data and checks full eligible-event coverage. The official-data parser is shared, so this is an independent metric implementation, not an independent data interpretation. The dedicated GitHub Actions workflow downloads data, runs the evaluation and archives results, with no redistributed official CSV.

This is a **conditional elimination prediction component**, not the complete contest, not fan-share truth, and not an official TB-MathModel leaderboard score. Do not tune on holdout or present synthetic fixtures as real results.

For the external TB-MathModel evaluation, use the upstream repository at commit `f4ea69de420aff2a9b5cff92c5d76f953b171650` and original Harbor task/verifier in a separate environment. Compare the same model, agent, task list, resource budget and multiple seeds with/without SIMODE; never expose oracle files to the agent. The upstream 18 tasks (MCM/CUMCM A–C, 2023–25) are public and may be contaminated; reserve new tasks for independent validation. The external full suite has not been run by SIMODE.
