"""Exact dominance filtering and certified biobjective continuous LP sampling."""
import math
from scripts.certificate import certify


def frontier(points, objectives):
    """All criteria are minimized. Keep one representative of equal objective vectors."""
    unique = {}
    for p in points:
        values = tuple(p[k] for k in objectives)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Nonfinite Pareto objective")
        unique.setdefault(values, p)
    return [p for a,p in sorted(unique.items()) if not any(
        b != a and all(x <= y for x,y in zip(b,a)) for b in unique)]


def biobjective(spec):
    """Epsilon-constraint grid plus lexicographic tie resolution, not a full frontier proof."""
    objectives = spec["objectives"]
    names = spec["variables"]
    steps = spec.get("steps", 11)
    if len(objectives) != 2 or type(steps) is not int or not 2 <= steps <= 41:
        raise ValueError("Two objectives and 2–41 grid points required")
    if not 1 <= len(names) <= 40 or not 1 <= len(spec["constraints"]) <= 120:
        raise ValueError("Invalid LP size")
    costs = []
    for o in objectives:
        if o["sense"] not in ("min", "max") or set(o["coefficients"]) - set(names):
            raise ValueError("Invalid objective")
        costs.append({k: float(v)*(1 if o["sense"]=="min" else -1)
                      for k,v in o["coefficients"].items()})
    common = {k:spec[k] for k in ("variables","constraints")}
    common["bounds"] = spec.get("bounds",{})
    def solve(cost, extra=()):
        cert = certify(dict(common, sense="min", objective=cost,
                            constraints=common["constraints"]+list(extra)))
        if not cert["certified"]:
            raise ValueError("Uncertified epsilon subproblem")
        return cert
    def row(cost, limit):
        return {"coefficients":cost,"relation":"<=","rhs":limit}
    def value(cost,x):
        return math.fsum(v*x[k] for k,v in cost.items())
    def lex(first,second,extra=()):
        a=solve(costs[first],extra)
        b=solve(costs[second],list(extra)+[row(costs[first],a["objective"])])
        x=b["solution"]
        return {"solution":x,"f0":value(costs[0],x),"f1":value(costs[1],x),
                "primary_certificate":a,"secondary_certificate":b}
    left,right=lex(0,1),lex(1,0)
    lo,hi=right["f1"],left["f1"]
    if hi < lo-1e-7:
        raise ValueError("Inconsistent objective range")
    records=[left,right]
    for i in range(1,steps-1):
        limit=lo+(hi-lo)*i/(steps-1)
        records.append(lex(0,1,[row(costs[1],limit)]))
    out=frontier(records,("f0","f1"))
    for p in out:
        p["objectives"]=[p["f0"]*(1 if objectives[0]["sense"]=="min" else -1),
                         p["f1"]*(1 if objectives[1]["sense"]=="min" else -1)]
    return {"frontier":out,"attempted":len(records),"objective_senses":[o["sense"] for o in objectives],
            "scope":"Sampled finite epsilon grid of a continuous linear biobjective problem; floating-point certificates, not complete nonlinear or integer Pareto enumeration."}
