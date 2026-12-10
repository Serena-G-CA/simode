# Modeling extensions

Run the bundled plan with `python -m scripts.pipeline run examples/modeling_expansion.json runs/expansion`, then audit it. The example is an execution regression, not an agent benchmark.

- `nonlinear`: named finite bounds, objective terms, sense (min/max), and optional constraints with terms, relation and rhs. A term contains coefficient and powers (a variable-to-integer-exponent mapping). Degree at most six. Seeded SLSQP multistart only; feasible local candidates, not global certificates.
- `reasoning`: variables, left and right polynomial term lists, relation, and a rational grid per variable. Exact coefficient cancellation proves identities; exact point evaluations can refute a claim. Inconclusive is not proof. An executed task can contain a counterexample.
- `lunar`: continuous average-flow capacity in tonnes/year, cost per delivered tonne, emissions per delivered tonne, population, daily water consumption, recovery, availability and success rates. The 2026 B prompt gives a 100 million tonne construction target, 100,000 residents, 179,000 tonnes/year per harbor under one interpretation, and 100–150 tonnes per rocket. The example assumes three such harbors and effective end-to-end delivery with sufficient second-leg capacity. All other engineering and cost parameters are illustrative. No site-specific optimization or recommendation letter.
- `fan_votes`: positive judge totals and zero-based eliminated index. For percentage-rule weeks, constrain nonnegative fan shares summing to one so the observed eliminated contestant has a lowest combined score. Coordinate-wise LP extrema give identification bounds, not confidence intervals. The representative mean of extreme witnesses is one feasible estimate, not a uniquely identified vote. Rank comparison is illustrative and does not model judges' saves. No claim of full official dataset evaluation.

Sources: [2026 B](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_B.pdf), [2026 C](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_C.pdf).

## Real-data replay

Use the official C CSV with the fan_share_replay module, or a pipeline task with kind fan_dataset and csv set to a plan-relative filename. It uses total judge scores, filters seasons 3–27 and records excluded or infeasible weeks. Missing seasons remain visible. It does not establish that the input is authentic merely by hashing it; obtain the file from COMAP and verify provenance separately. The synthetic schema unit test is not a real-data experiment.

The lunar deadline frontier uses the feasible interval for elevator tonnes at each deadline; the cost and emissions minima lie at interval endpoints. It is a discrete sweep of deadline values, not a claim of an exhaustive Pareto frontier. Studio accepts only bounded local numeric task kinds (no CSV paths or external model calls), and exports checked run files and a manuscript draft. The outline is editable and is not autonomously authored.
