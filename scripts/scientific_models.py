"""Finite-scenario robust LP and bounded polynomial dynamics; no new dependencies."""
import math
import numpy as np
from scipy.integrate import solve_ivp
from scripts.certificate import certify
from scripts.engine import compile_model
from scripts.nonlinear import polynomial


def robust_lp(spec):
    """Single here-and-now decision minimizing worst-case cost (or maximizing utility)."""
    names, scenarios, sense = spec["variables"], spec["scenarios"], spec["sense"]
    if not isinstance(names, list) or not 1 <= len(names) <= 30 or any(
            not isinstance(n, str) or not n or n == "_worst" for n in names) or len(set(names)) != len(names):
        raise ValueError("Invalid robust decision names")
    if sense not in ("min", "max") or not isinstance(scenarios, list) or not 2 <= len(scenarios) <= 20:
        raise ValueError("Expected 2–20 scenarios and a valid objective sense")
    bounds = spec.get("bounds", {})
    if set(bounds) - set(names):
        raise ValueError("Unknown decision bound")
    common = {"variables": names, "sense": sense, "bounds": bounds}
    rows, models = [], []
    for scenario in scenarios:
        model = dict(common, objective=scenario["objective"], constraints=scenario["constraints"])
        compiled = compile_model(model)
        models.append(compiled)
        rows.extend(scenario["constraints"])
        # For minimization, every scenario cost <= epigraph; reverse for maximization.
        rows.append({"coefficients": dict(scenario["objective"], _worst=-1),
                     "relation": "<=" if sense == "min" else ">=", "rhs": 0})
    if len(rows) > 200:
        raise ValueError("Too many robust constraints")
    robust = certify(dict(common, variables=names + ["_worst"], objective={"_worst": 1},
                          bounds=dict(bounds, _worst=[None, None]), constraints=rows))
    if not robust["certified"]:
        raise ValueError("Robust LP has no certified optimum")
    x = np.array([robust["solution"][n] for n in names])
    objectives = [float(np.asarray(m["c"]) @ x) for m in models]
    residuals = [max(0., float(np.max(np.asarray(m["A_ub"]) @ x - m["b_ub"]))) for m in models]
    worst = (max if sense == "min" else min)(objectives)
    if max(residuals) > 1e-7 or not math.isclose(worst, robust["objective"], rel_tol=1e-7, abs_tol=1e-7):
        raise ValueError("Worst-case objective or scenario feasibility mismatch")
    nominal = certify(dict(common, objective=scenarios[0]["objective"], constraints=scenarios[0]["constraints"]))
    if not nominal["certified"]:
        raise ValueError("Nominal comparison is not certified")
    price = (objectives[0] - nominal["objective"]) * (1 if sense == "min" else -1)
    if price < -1e-7 * max(1., abs(nominal["objective"])):
        raise ValueError("Nominal optimum comparison inconsistent")
    return {"solution": dict(zip(names, x.tolist())), "objective": worst,
            "scenario_objectives": objectives, "max_scenario_violation": max(residuals),
            "nominal_objective": nominal["objective"], "nominal_robust_objective": objectives[0],
            "price_of_robustness": max(0., price), "certificate": robust,
            "scope": "Floating-point certificate over the enumerated finite scenarios only; no recourse or distribution guarantee."}


def polynomial_ode(spec):
    """Autonomous named polynomial vector fields with an explicit work budget."""
    names = spec["states"]
    if not isinstance(names, list) or not 1 <= len(names) <= 8 or any(
            not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
        raise ValueError("Invalid state names")
    if set(spec["rhs"]) != set(names):
        raise ValueError("One derivative per state required")
    y = np.asarray(spec["initial"], float)
    t = np.asarray(spec["times"], float)
    if y.shape != (len(names),) or t.ndim != 1 or not 2 <= len(t) <= 1000 or not np.isfinite(y).all() or not np.isfinite(t).all() or not np.all(np.diff(t) > 0):
        raise ValueError("Invalid initial state or time grid")
    fields = [polynomial(spec["rhs"][n], names) for n in names]
    bounds = spec.get("state_bounds", {})
    if set(bounds) - set(names):
        raise ValueError("Unknown state bound")
    for pair in bounds.values():
        if len(pair) != 2 or any(v is not None and not math.isfinite(float(v)) for v in pair) or (
                pair[0] is not None and pair[1] is not None and pair[0] > pair[1]):
            raise ValueError("Invalid state bound")
    invariants = spec.get("invariants", [])
    if not isinstance(invariants, list) or len(invariants) > 8:
        raise ValueError("Invalid invariant list")
    vectors = []
    for row in invariants:
        if set(row) - set(names):
            raise ValueError("Unknown invariant state")
        a = np.asarray([row.get(n, 0) for n in names], float)
        if not np.isfinite(a).all() or not np.any(a):
            raise ValueError("Invalid invariant")
        vectors.append(a)
    def integrate(tol):
        calls = 0
        def rhs(_, state):
            nonlocal calls
            calls += 1
            if calls > 20000 or not np.isfinite(state).all() or np.max(np.abs(state)) > 1e12:
                raise ValueError("ODE work or state bound exceeded")
            out = [f(state) for f in fields]
            if not np.isfinite(out).all():
                raise ValueError("Nonfinite derivative")
            return out
        result = solve_ivp(rhs, (t[0], t[-1]), y, t_eval=t, rtol=tol, atol=tol * .01)
        if not result.success or result.y.shape != (len(names), len(t)) or not np.isfinite(result.y).all():
            raise ValueError("ODE integration failed")
        return result.y.T, calls
    coarse, n1 = integrate(1e-7)
    fine, n2 = integrate(1e-9)
    if not np.allclose(coarse, fine, rtol=1e-5, atol=1e-7):
        raise ValueError("ODE refinement check failed")
    for n, (lo, hi) in bounds.items():
        v = fine[:, names.index(n)]
        if (lo is not None and np.min(v) < lo - 1e-7) or (hi is not None and np.max(v) > hi + 1e-7):
            raise ValueError("Sampled state bound violated: " + n)
    errors = []
    for a in vectors:
        expected = float(a @ y)
        drift = float(np.max(np.abs(fine @ a - expected)))
        if drift > 1e-7 * max(1., abs(expected)):
            raise ValueError("Sampled conservation check failed")
        errors.append(drift)
    return {"times": t.tolist(), "states": names, "solution": fine.tolist(),
            "final_state": dict(zip(names, fine[-1].tolist())),
            "max_refinement_difference": float(np.max(np.abs(coarse-fine))),
            "invariant_drift": errors, "rhs_evaluations": [n1, n2],
            "scope": "Numerical refinement and supplied invariants at sampled times; no continuous-time bound or analytical proof."}
