# Verified polynomial formulation

The formulation compiler accepts a deliberately bounded mathematical language:
one to six variables, finite bounds, rational polynomial coefficients, and up
to 30 constraints. Every variable, objective, constraint and coefficient term
must have a verbatim source quote or explicitly identified assumption.

Each variable and coefficient declares base-dimension exponents, such as
`{"L": 1, "T": -1}` for velocity. Values must already be in consistent units;
dimension checks do not perform unit conversion or validate coefficient values.
The right-hand side of a constraint uses the constraint's declared dimension.

The compiler checks dimensions, quote presence, and polynomial structure; it
derives exact rational gradients, Hessians and constraint Jacobians, then
reuses the bounded numerical solver. It does not prove global optimality or
semantic fidelity of a quote. All assumptions and proposals need review.

Offline:
```bash
python -m scripts.formulation brief.txt checked.json --model formulation.json
```

Optional model-driven structural repair (explicit consent; brief and previous
proposal are sent to the configured builder):
```bash
python -m scripts.formulation brief.txt run-dir --allow-external-model --attempts 3
```

The attempt budget is fixed; every rejected candidate and diagnostic is saved.
A checked candidate is not a verified answer to a full contest problem.
See tests/test_formulation.py for the complete input schema and examples.
