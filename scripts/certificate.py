"""Independent primal/dual certificate for named continuous LPs."""
import numpy as np
from scipy.optimize import linprog
from scripts.engine import compile_model

def certify(spec, tol=1e-7):
    m=compile_model(spec)
    if m["sense"] not in ("min","max"): raise ValueError("Unknown objective sense")
    A,b=np.asarray(m["A_ub"]),np.asarray(m["b_ub"])
    c=np.asarray(m["c"])*(-1 if m["sense"]=="max" else 1)
    bounds=m["bounds"]
    result=linprog(c,A_ub=A,b_ub=b,bounds=bounds,method="highs")
    if not result.success:
        return dict(certified=False,status=int(result.status),message=result.message)
    x=result.x
    # For minimization, row and upper multipliers are nonpositive, lower nonnegative.
    y=result.ineqlin.marginals; l=result.lower.marginals; u=result.upper.marginals
    lo=np.array([v[0] if v[0] is not None else -np.inf for v in bounds])
    hi=np.array([v[1] if v[1] is not None else np.inf for v in bounds])
    fl,fu=np.isfinite(lo),np.isfinite(hi)
    primal=max(0.,float(np.max(A@x-b)),float(np.max(np.r_[lo[fl]-x[fl],x[fu]-hi[fu],0.])))
    dual=max(float(np.max(np.abs(c-A.T@y-l-u))),float(np.max(np.r_[y,-l,u,abs(l[~fl]),abs(u[~fu]),0.])))
    pobj=float(c@x); dobj=float(b@y+lo[fl]@l[fl]+hi[fu]@u[fu])
    gap=abs(pobj-dobj)
    certified=bool(primal<=tol and dual<=tol and gap<=tol*max(1,abs(pobj),abs(dobj)))
    return dict(certified=certified,solution=dict(zip(spec["variables"],x.tolist())),
                objective=float(np.asarray(m["c"])@x),primal_residual=primal,dual_residual=dual,
                duality_gap=gap,multipliers=dict(rows=y.tolist(),lower=l.tolist(),upper=u.tolist()),
                scope="Floating-point primal/dual certificate for the compiled LP only.")
