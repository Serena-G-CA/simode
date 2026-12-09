"""Bounded modeling runner: compile structured LPs and independently audit results."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scripts.solve import solve

def compile_model(spec):
    # Natural language interpretation is deliberately outside this trusted compiler.
    names = spec["variables"]
    if not names or len(set(names)) != len(names) or any(not isinstance(n,str) or not n for n in names):
        raise ValueError("Invalid variable names")
    def vector(mapping):
        if set(mapping) - set(names):
            raise ValueError("Unknown variable")
        v = [float(mapping.get(n,0)) for n in names]
        if not all(math.isfinite(x) for x in v):
            raise ValueError("Nonfinite coefficient")
        return v
    A, b = [], []
    for row in spec["constraints"]:
        v, rhs = vector(row["coefficients"]), float(row["rhs"])
        if not math.isfinite(rhs):
            raise ValueError("Nonfinite RHS")
        relation = row["relation"]
        if relation not in ("<=", ">=", "="):
            raise ValueError("Unsupported relation")
        if relation in ("<=", "="):
            A.append(v); b.append(rhs)
        if relation in (">=", "="):
            A.append([-x for x in v]); b.append(-rhs)
    if not A:
        raise ValueError("At least one constraint required")
    bounds = spec.get("bounds", {})
    if set(bounds) - set(names):
        raise ValueError("Unknown bound variable")
    pairs = [bounds.get(n,[0,None]) for n in names]
    for lo,hi in pairs:
        if any(x is not None and not math.isfinite(float(x)) for x in (lo,hi)):
            raise ValueError("Nonfinite bound")
        if lo is not None and hi is not None and lo > hi:
            raise ValueError("Inconsistent bounds")
    return dict(kind="lp", c=vector(spec["objective"]), A_ub=A, b_ub=b,
                bounds=pairs, sense=spec["sense"])

def review(spec, result, tolerance=1e-7):
    """Recompute primal feasibility from original named constraints, not solver flags."""
    findings = []
    if not result.get("success"):
        return dict(passed=False, findings=["Solver did not return a successful solution"])
    names = spec["variables"]
    x = result.get("x", [])
    if len(x)!=len(names) or not all(math.isfinite(v) for v in x):
        return dict(passed=False,findings=["Invalid solution vector"])
    values = dict(zip(names,x))
    def dot(coeff):
        return math.fsum(float(c)*values[n] for n,c in coeff.items())
    for i,row in enumerate(spec["constraints"]):
        delta = dot(row["coefficients"])-float(row["rhs"])
        violation = abs(delta) if row["relation"]=="=" else delta if row["relation"]=="<=" else -delta
        if not math.isfinite(violation) or violation > tolerance:
            findings.append(f"Constraint {i+1} violated")
    for n,v in values.items():
        lo,hi = spec.get("bounds",{}).get(n,[0,None])
        if (lo is not None and v < lo-tolerance) or (hi is not None and v > hi+tolerance):
            findings.append(f"Bound violated: {n}")
    objective = dot(spec["objective"])
    claimed = result.get("objective",float("nan"))
    if not math.isfinite(claimed) or not math.isclose(objective,claimed,rel_tol=tolerance,abs_tol=tolerance):
        findings.append("Objective mismatch")
    return dict(passed=not findings, findings=findings, recomputed_objective=objective,
                scope="Primal feasibility and objective consistency only; not proof of optimality")

def run(spec):
    model = compile_model(spec)
    result = solve(model)
    check = review(spec,result)
    return dict(model=model,result=result,review=check,
                status="primal_verified" if check["passed"] else "blocked",
                input_sha256=hashlib.sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path); p.add_argument("output",type=Path)
    args=p.parse_args()
    record=run(json.loads(args.spec.read_text(encoding="utf-8")))
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(record,f,indent=2,allow_nan=False)
    return 0 if record["review"]["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
