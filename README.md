# SIMODE
**Mathematical modeling, grounded in computation.**

SIMODE is an independent agent skill for applied mathematics and modeling competitions. It combines a structured modeling workflow with executable solvers and evidence checks. It is not a desktop application or a fully autonomous multi-model service yet.

## Quick start
Python 3.10+; install NumPy and SciPy with `python -m pip install -r requirements.txt`.

```sh
python scripts/solve.py examples/allocation.json result.json
python -m unittest discover -s tests -v
```

Load `SKILL.md` in a compatible agent host and supply your problem and data. The host provides language-model reasoning and any authorized literature retrieval. The numerical CLI supports linear programming (including a feasibility audit), least-squares regression with held-out evaluation, and TOPSIS with explicit benefit/cost directions. See `references/methods.md` for selection and validation guidance. Outputs include input hashes. No model API keys are required for the numerical examples.

The allocation example maximizes 3x + 2y subject to x + y ≤ 4, x ≤ 2, and nonnegative variables. Its optimum is (2, 2), with objective 10. Set `sense` to `max` or `min` (default).

## Scope
Current: modeling protocol, method selection, three numerical solvers, reproducible examples and tests. Planned: persistent workflow, literature verification, independent external-model review, sensitivity analysis automation, LaTeX compilation and competition-specific templates. Check current competition rules before use.

Inspired by the public workflow description of [Modex](https://github.com/N-allpass/modex-mh-agent); independently implemented, no product source copied.
