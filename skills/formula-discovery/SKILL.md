---
name: simode-formula-discovery
description: Discover interpretable bounded expressions, assess multiobjective tradeoffs, and verify numerical outputs on frozen evaluation data.
---
# Formula and tradeoff discovery

Use the root SIMODE and model-discovery skills. Read references/formula_pareto_benchmark.md. Use scripts/discovery_cli.py for finite numeric symbolic regression and continuous biobjective LP. Define units and permitted operators, freeze training/validation/test splits and complexity tolerance; inspect expression domains and physical interpretation. Do not select on holdout. For tradeoffs, report nondominated sampled solutions and certificate scope, not a single optimum without preferences. Run separate scoring against frozen answer data; official C component via benchmarks/contest_score.py; full contest evaluations require original external verifiers. Record failed attempts and unresolved limitations before manuscript delivery.
