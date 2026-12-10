"""Bounded polynomial models: typed expressions, multistart and residual checks."""
import math
import numpy as np
from scipy.optimize import minimize

def polynomial(terms, names):
    if not isinstance(terms,list) or not 1<=len(terms)<=100:
        raise ValueError("Expected 1–100 polynomial terms")
    compiled=[]
    for term in terms:
        c=float(term["coefficient"])
        powers=term.get("powers",{})
        if not math.isfinite(c) or set(powers)-set(names):
            raise ValueError("Invalid coefficient or variable")
        if any(type(p)!=int or not 0<=p<=6 for p in powers.values()) or sum(powers.values())>6:
            raise ValueError("Polynomial degree must be at most six")
        compiled.append((c,tuple(powers.get(n,0) for n in names)))
    def evaluate(x):
        return math.fsum(c*math.prod(float(v)**p for v,p in zip(x,exponents)) for c,exponents in compiled)
    return evaluate

def solve(spec):
    bounds=spec["bounds"]
    if not isinstance(bounds,dict) or not 1<=len(bounds)<=12 or any(not isinstance(n,str) or not n for n in bounds):
        raise ValueError("Expected 1–12 named variables")
    names=list(bounds)
    b=np.asarray(list(bounds.values()),float)
    if b.shape!=(len(names),2) or not np.isfinite(b).all() or np.any(b[:,0]>=b[:,1]):
        raise ValueError("Finite nondegenerate bounds required")
    sense=spec.get("sense","min")
    if sense not in ("min","max"): raise ValueError("Invalid sense")
    sign=1 if sense=="min" else -1
    obj=polynomial(spec["objective"],names)
    rows=spec.get("constraints",[])
    if not isinstance(rows,list) or len(rows)>30: raise ValueError("Too many constraints")
    constraints=[]
    for row in rows:
        fn=polynomial(row["terms"],names)
        relation=row["relation"]
        rhs=float(row["rhs"])
        if relation not in ("<=",">=","=") or not math.isfinite(rhs): raise ValueError("Invalid constraint")
        constraints.append((fn,relation,rhs))
    def violation(x):
        if not np.isfinite(x).all(): return math.inf
        v=[0.,float(np.max(b[:,0]-x)),float(np.max(x-b[:,1]))]
        for fn,rel,rhs in constraints:
            delta=fn(x)-rhs
            v.append(abs(delta) if rel=="=" else delta if rel=="<=" else -delta)
        return max(v)
    sc=[]
    for fn,rel,rhs in constraints:
        sc.append(dict(type="eq" if rel=="=" else "ineq",fun=lambda x,f=fn,r=rel,h=rhs: h-f(x) if r=="<=" else f(x)-h))
    count=spec.get("starts",8)
    if type(count)!=int or not 1<=count<=32: raise ValueError("Invalid start budget")
    rng=np.random.default_rng(42)
    starts=[b.mean(axis=1)]+[rng.uniform(b[:,0],b[:,1]) for _ in range(count-1)]
    trace=[]; best=None
    for start in starts:
        try:
            r=minimize(lambda x:sign*obj(x),start,method="SLSQP",bounds=b,constraints=sc,options={"maxiter":300,"ftol":1e-10})
            residual=violation(r.x)
            value=obj(r.x)
            ok=bool(r.success and math.isfinite(value) and math.isfinite(residual) and residual<=1e-6)
            trace.append(dict(success=ok,objective=value if math.isfinite(value) else None,max_violation=residual if math.isfinite(residual) else None))
            if ok and (best is None or sign*value<sign*best[0]): best=(value,r.x.copy(),residual)
        except (ArithmeticError,ValueError):
            trace.append(dict(success=False,reason="Numerical failure"))
    if best is None: raise ValueError("No checked local solution")
    value,x,residual=best
    return dict(variables=dict(zip(names,map(float,x))),objective=value,max_violation=residual,starts=trace,
                scope="Feasible local candidate from multistart SLSQP; no global optimality certificate.")
