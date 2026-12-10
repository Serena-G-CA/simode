# Scientific models: robustness and dynamics

Two independently implemented extensions reuse the existing SciPy and NumPy dependencies, existing polynomial evaluator and LP certificate. They are available via the solver router and the model-discovery graph.

## Finite-scenario robust LP

Inspired by [Pyomo PyROS uncertainty sets](https://pyomo.readthedocs.io/en/stable/explanation/solvers/pyros/uncertainty_sets.html) and [CVXPY linear programming](https://www.cvxpy.org/examples/basic/linear_program.html). No upstream code is copied. This is a finite-scenario, single-decision LP, **not** PyROS's general two-stage adjustable nonlinear solver.

A shared decision must satisfy every enumerated scenario. Introduce an epigraph/hypograph variable to optimize the worst objective. The first scenario is the explicitly designated nominal case. Report the nominal optimum, nominal objective under the robust decision, worst-case objective, all scenario objectives, maximum constraint violation, the nominal price of robustness, and the floating-point primal/dual certificate.

```json
{"kind":"robust_lp","spec":{"variables":["x"],"sense":"max","bounds":{"x":[0,10]},
 "scenarios":[{"objective":{"x":3},"constraints":[{"coefficients":{"x":1},"relation":"<=","rhs":8}]},
              {"objective":{"x":2},"constraints":[{"coefficients":{"x":1},"relation":"<=","rhs":5}]}]}}
```

The solution is x=5, worst utility 10, nominal optimum 24, nominal utility of the robust decision 15, and nominal price 9. This does not establish scenario probabilities, recourse, or robustness outside the supplied set.

## Polynomial ODE

Uses [SciPy solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) with two tolerance levels. Named autonomous polynomial right-hand sides reuse the existing bounded polynomial grammar. No generated code is evaluated.

```json
{"kind":"polynomial_ode","spec":{"states":["S","I","R"],"initial":[0.99,0.01,0],"times":[0,1,2],
 "rhs":{"S":[{"coefficient":-0.3,"powers":{"S":1,"I":1}}],
        "I":[{"coefficient":0.3,"powers":{"S":1,"I":1}},{"coefficient":-0.1,"powers":{"I":1}}],
        "R":[{"coefficient":0.1,"powers":{"I":1}}]},
 "state_bounds":{"S":[0,1],"I":[0,1],"R":[0,1]},"invariants":[{"S":1,"I":1,"R":1}]}}
```

Returns sampled trajectories, final state, RHS call counts, refinement difference and invariant drift. The solver rejects divergence, excessive RHS evaluations, nonfinite values, sampled bound violations and failed conservation checks. An invariant checked at sample times is not an analytical invariant proof; the solver does not certify intermediate-time bounds, parameter identifiability or scientific validity.

The graph supports existing linear ODE and bounded polynomial nonlinear optimization too. A local feasible nonlinear optimum is not a global certificate.

## Knowledge retrieval

The existing method library now maps common Chinese mathematical terms to English retrieval tags and links robust LP and polynomial dynamics to executable solvers. This is transparent lexical retrieval, not embedding RAG or verified online literature search.

Run the analytic regression tests:

```bash
python -m unittest discover -s tests -p 'test_scientific_models.py' -v
```

All fixtures are synthetic and independently checkable, not competition scores.
