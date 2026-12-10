# Scientific experiments

Reuse one isolated runner and one budgeted selection loop across regression and scientific tasks. The trusted host, not generated code, computes scores. Validation diagnostics alone guide repair. The selected source is frozen before test scenarios; test outcomes never go back to the builder.

```bash
python -m scripts.scientific_agent ode runs/ode --image python:3.12-slim --allow-external-model
python -m scripts.scientific_agent optimization runs/allocation --image python:3.12-slim --allow-external-model
python -m scripts.scientific_agent simulation runs/simulation --image python:3.12-slim --allow-external-model
python -m scripts.scientific_agent statistics runs/stars --csv 2026_MCM_Problem_C_Data.csv --image python:3.12-slim --allow-external-model
```

The image must already exist locally. Use a trusted scientific image with NumPy/SciPy if required by generated code. The default examples do not imply those libraries are available in python:3.12-slim.

| Domain | Host check and score | Scope |
| --- | --- | --- |
| ODE | SOC bounds, monotonicity and MAE against piecewise energy balance | 2026 A illustrative loads |
| Optimization | Mass balance, deadline capacity and relative cost gap to analytic optimum | 2026 B simplified continuous allocation |
| Simulation | Probability range and absolute error against exact binomial tail | Illustrative independent reliability |
| Statistics | Normalized roster probabilities and log loss; season splits 1–24/25–29/30–34 | 2026 C conditional single elimination with original CSV |

Official problem source: https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/

Unit tests use deterministic proposers and fixtures, not live AI. A Docker smoke test runs allocation code in a real container. The A/B tests check component mathematics, not empirical calibration; C requires an original data run. Cases are public development scenarios, not an independent blind agent benchmark. Statistical labels for query events remain host-side, but historical labels are passed to fitting code. No claim of general PDE, arbitrary optimization or full competition performance.
