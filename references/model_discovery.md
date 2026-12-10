# Verified model discovery

This is an original SIMODE implementation of a bounded scenario-based modeling loop. It reuses the existing typed solver dispatch and method library, without copying upstream code or adding dependencies.

## Design provenance

| Reference | Observed design | SIMODE adaptation |
| --- | --- | --- |
| [MM-Agent (NeurIPS 2025)](https://proceedings.neurips.cc/paper_files/paper/2025/hash/1ddd6c6909c2a7acf877ce0f84abf6eb-Abstract-Conference.html), [repository](https://github.com/usail-hkust/LLM-MM-Agent) (GPL-3.0) | Open-ended analysis, formulation, solving, reporting | Frozen source-linked question contract and executable graphs; no GPL code imported |
| [AIDE](https://github.com/AIcrowd/aicrowd-aide/blob/40dcf28fc3a39e93c7192acec0c9e2e9bffa973d/aide/agent.py) (MIT) | Draft, debug and improve nodes with parent lineage | Deterministic, budgeted graph search, host-computed validation score, frozen selection |
| [OptiMUS](https://github.com/teshnizi/OptiMUS) (MIT) | Structured optimization formulation and agent-based handling of larger problems | Reuse SIMODE solver schemas and link verified upstream outputs; no imported code or dataset |
| [TB-MathModel](https://github.com/wxj630/terminal-bench-math-modeling) (Apache-2.0) | Contest-style executable deliverables, independent scoring and baseline/reference comparisons | Host-owned checks, explicit denominator, baseline-relative held-out score; not its official scorer |
| [Math Modeling Skill](https://github.com/XiaoMaColtAI/math-modeling-skill) | Phase boundaries, independent quality gates and return-to-stage feedback | Subskill protocol with mandatory source and evidence gates; no code or text imported, license unconfirmed |

Upstream design patterns are acknowledged, not claimed as original inventions. No upstream source, data or oracle files are redistributed.

## Contract

Public problem JSON:

```json
{"brief":"Estimate a probability. Allocate resources.",
 "requirements":{"estimate":"Estimate a probability.","allocate":"Allocate resources."},
 "inputs":["successes","trials","capacity"]}
```

A candidate is a JSON object with a `tasks` list. Each task has an exact required `id` and `source`, a `kind`, solver `spec`, nonempty `rationale` and an `assumptions` list. Graph task order is topological. The supported kinds include named LP, MILP, positive-definite quadratic optimization, beta-binomial, TOPSIS, bounded polynomial nonlinear optimization, linear ODE, finite-scenario robust LP and polynomial ODE. See [scientific models](scientific_models.md) for the new typed contracts. For these solver specifications see the existing execution/runtime guides.

Within a spec, `{"$input":"capacity"}` resolves a scenario input and `{"$ref":["estimate","mean"]}` resolves the previous checked solver result. Paths can include integer list indexes. References to later tasks, missing fields or unchecked tasks fail; there is no expression evaluation or generated-code execution.

Validation and holdout are lists of independently designed cases. Every case includes all declared public input keys and a check for every task. Checks specify the target task, result path, expected number, absolute tolerance and relative tolerance. All cases count in the score, including failed executions. Exact repeated input scenarios across splits are rejected.

```json
[{"inputs":{"successes":2,"trials":3,"capacity":10},
  "checks":[{"task":"estimate","path":["mean"],"expected":0.6,"atol":1e-8,"rtol":0},
            {"task":"allocate","path":["objective"],"expected":6,"atol":1e-8,"rtol":0}]}]
```

The baseline uses the same task schema. A replay file is an array of exactly the specified number of proposals. An optional external builder receives the public problem, method cards, graph lineage and aggregate validation feedback only. Do not include oracle values in the public brief or candidate files.

```bash
python -m scripts.modeling_loop problem.json validation.json holdout.json baseline.json runs/discovery --proposals proposals.json --budget 4
# Or, with explicit permission and a configured SIMODE_BUILDER endpoint:
python -m scripts.modeling_loop problem.json validation.json holdout.json baseline.json runs/discovery-agent --allow-external-model --budget 6
python -m unittest discover -s tests -p 'test_modeling_loop.py' -v
```

The loop archives the frozen protocol, each candidate and validation outcome, selected graph hash before holdout, selected/baseline holdout outputs, and summary. A nonzero CLI exit means not all checks passed (or execution failed). An evaluated result is not scientific approval.

## Scope

The bundled unit fixture models a posterior estimate feeding a downstream LP. It is synthetic, not a real contest result. The proposer can overfit aggregate validation feedback, and a finite held-out scenario set cannot prove model validity. The problem contract and external checks need independent domain expertise. Hashes detect changes relative to a trusted reference; they do not make a writable directory tamper-proof. Semantic source fidelity and scientific assumptions remain subject to review.

The initial implementation does not import or execute the official MM-Bench or TB-MathModel runner, does not solve arbitrary nonlinear/ODE graphs outside the supported structured schemas, and does not implement automatic paper drafting or external knowledge retrieval. Run official external benchmarks in a separate environment with their original verifiers and report results, budgets and model versions separately. Do not substitute this component fixture for those evaluations.
