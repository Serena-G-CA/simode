"""Structured numerical methods; no generated Python execution."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint, minimize
from scipy.integrate import solve_ivp
from scipy.stats import beta
from scripts.engine import compile_model, review

def solve_extended(p):
    kind=p["kind"]
    if kind=="milp":
        spec=p["spec"]; m=compile_model(spec)
        if m["sense"] not in ("min","max"): raise ValueError("Invalid sense")
        mask=np.asarray(p["integrality"])
        if mask.shape!=(len(m["c"]),) or not np.isin(mask,[0,1]).all(): raise ValueError("Invalid integrality")
        c=np.asarray(m["c"]); lo,hi=zip(*m["bounds"])
        r=milp(c if m["sense"]=="min" else -c,integrality=mask,
               bounds=Bounds([float("-inf") if v is None else v for v in lo],[float("inf") if v is None else v for v in hi]),
               constraints=LinearConstraint(m["A_ub"],-np.inf,m["b_ub"]),options={"time_limit":30})
        result={"success":bool(r.success),"status":str(r.message)}
        if r.success:
            result.update(x=r.x.tolist(),objective=float(c@r.x))
            result["review"]=review(spec,result)
            result["integrality_error"]=float(np.max(np.abs(r.x[mask==1]-np.round(r.x[mask==1])),initial=0))
            result["verified"]=bool(result["review"]["passed"] and result["integrality_error"]<=1e-7)
        return result
    if kind=="beta_binomial":
        a,b=float(p["alpha"]),float(p["beta"])
        s,n=p["successes"],p["trials"]
        if not np.isfinite([a,b]).all() or min(a,b)<=0 or type(s)!=int or type(n)!=int or not 0<=s<=n: raise ValueError("Invalid posterior inputs")
        a,b=a+s,b+n-s
        return {"alpha":a,"beta":b,"mean":a/(a+b),"credible_interval_95":beta.ppf([.025,.975],a,b).tolist()}
    if kind=="monte_carlo_pi":
        n=p["samples"]
        if type(n)!=int or not 2<=n<=1000000: raise ValueError("Invalid sample count")
        rng=np.random.default_rng(p["seed"])
        inside=(rng.random((n,2))**2).sum(axis=1)<=1
        q=float(inside.mean())
        from scipy.stats import binomtest
        interval=binomtest(int(inside.sum()),n).proportion_ci()
        return {"estimate":4*q,"confidence_interval_95":[4*interval.low,4*interval.high],"samples":n,"seed":p["seed"]}
    if kind=="linear_ode":
        A=np.asarray(p["matrix"],float); y=np.asarray(p["initial"],float); t=np.asarray(p["times"],float)
        if y.ndim!=1 or A.shape!=(len(y),len(y)) or t.ndim!=1 or len(t)<2 or len(t)>10000 or not np.isfinite(A).all() or not np.isfinite(y).all() or not np.isfinite(t).all() or not np.all(np.diff(t)>0): raise ValueError("Invalid ODE input")
        def integrate(tol):
            r=solve_ivp(lambda _,v:A@v,(t[0],t[-1]),y,t_eval=t,rtol=tol,atol=tol*.01)
            if not r.success or not np.isfinite(r.y).all(): raise ValueError("Integration failed")
            return r.y
        coarse,fine=integrate(1e-6),integrate(1e-8)
        return {"times":t.tolist(),"solution":fine.T.tolist(),"max_refinement_difference":float(np.max(np.abs(coarse-fine)))}
    if kind=="quadratic":
        Q=np.asarray(p["Q"],float); c=np.asarray(p["c"],float)
        if c.ndim!=1 or not len(c) or Q.shape!=(len(c),len(c)) or not np.isfinite(Q).all() or not np.isfinite(c).all() or not np.allclose(Q,Q.T) or np.linalg.eigvalsh(Q).min()<=0: raise ValueError("Positive definite symmetric Q required")
        r=minimize(lambda x:float(.5*x@Q@x+c@x),np.zeros(len(c)),jac=lambda x:Q@x+c,method="BFGS",options={"gtol":1e-9})
        return {"success":bool(r.success),"x":r.x.tolist(),"objective":float(r.fun),"gradient_norm":float(np.linalg.norm(Q@r.x+c))}
    raise ValueError("Unsupported solver")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path); ap.add_argument("output",type=Path)
    a=ap.parse_args()
    result=solve_extended(json.loads(a.input.read_text()))
    with a.output.open("x") as f: json.dump(result,f,indent=2,allow_nan=False)
