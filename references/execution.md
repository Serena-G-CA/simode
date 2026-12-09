# Execution and review

The trusted compiler accepts a named linear programming specification. A human or host agent translates the problem into this schema and checks every coefficient against the source. This release does not provide a natural-language parser or arbitrary generated-code execution.

Run from the repository root:

```sh
python -m scripts.engine examples/named_lp.json result.json
python -m benchmarks.engine
```

The independent numerical checker uses the original constraints, not the solver's verification flag. It checks feasibility, bounds and objective consistency. It does not prove global optimality or validate the source interpretation. A failed review blocks delivery; revise the specification only with source evidence, save a new artifact and rerun. Never relax constraints just to pass.

## Contest benchmark protocol

Use the official COMAP problem archive (https://www.comap.com/contests/mcm-icm). Record year, problem, source URL, input hashes, allowed tools, time/token budget and frozen split before running. Keep each candidate's predictions and code. Score source coverage, numerical correctness, baseline comparison, leakage, reproducibility and missing deliverables separately. Use blinded human review for modeling decisions. The existing tennis benchmark covers a narrow subproblem only. The new LP fixture benchmark is synthetic; neither establishes full-contest capability.
