# Method selection and validation
| Problem | Baseline | Alternatives | Validation |
|---|---|---|---|
| Resource allocation | LP | MILP, robust optimization | constraint residuals, objective, perturb costs and capacities |
| Forecast | last observation | ARIMA, state-space, boosted trees | rolling-origin errors, no future leakage |
| Regression | ordinary least squares | ridge, nonlinear models | held-out errors, residuals, rank and condition diagnostics |
| Ranking | weighted sum | TOPSIS, outranking | weight sensitivity, rank reversal, correlated criteria |
| Network | shortest path | flow, routing | conservation, capacity, known small cases |
| Dynamics | Euler baseline | adaptive ODE, simulation | convergence, units, invariants |

For each model: define notation, units, data provenance, identifiability, assumptions, objective, constraints, algorithm, verification and limitations. Do not choose a complex method solely for novelty. Compare alternatives on the same data and evaluation protocol. For ranking, document stakeholder weights and test plausible alternatives. For optimization, a feasible point is not necessarily optimal. For stochastic experiments, record seeds and uncertainty.
