# Agent runtime and extended solvers

Set SIMODE_BUILDER_MODEL, SIMODE_BUILDER_KEY, SIMODE_MATH_MODEL, SIMODE_MATH_KEY, SIMODE_STATS_MODEL and SIMODE_STATS_KEY. Optional role-specific SIMODE_<ROLE>_URL selects an HTTPS OpenAI-compatible chat completions endpoint. Use distinct models/providers for diversity; separate calls alone do not establish statistical independence. Inputs are transmitted to configured providers. Only send authorized data. Keys are never saved in run artifacts.

```sh
python -m scripts.runtime brief.txt runs/agent --attempts 3
python -m scripts.extended examples/integer.json result.json
python -m benchmarks.suite benchmarks/contest_manifest.json local-contest-data
```

The runtime accepts eight allowlisted numerical method types. Forecasting remains a separate runner. It never executes model-generated code. Three separate API calls per attempt (builder and two reviewers), maximum five attempts. Artifacts retain each proposal, numerical result and reviewer decision. A successful review is a candidate, not a certified contest solution. API failures stop the run; partial artifacts remain. Mock clients test repair without spending tokens. The live provider integration requires user credentials and compatible models; it has not been live-tested.

Extended solver scope: MILP with primal/integrality checks; positive definite unconstrained quadratic minimization (not arbitrary nonlinear programming); conjugate beta-binomial inference; seeded Monte Carlo pi estimation; linear autonomous ODEs with refinement check. These are bounded building blocks, not general symbolic modeling.

The contest manifest registers 2023–2025 C briefs from the COMAP archive. Obtain original briefs and attachments, populate the data paths and run the suite. It measures intake only; it does not score full solutions. No missing case is counted as a successful result.
