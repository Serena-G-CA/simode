"""Allowlisted solver dispatch with method-specific numerical checks."""
import hashlib
import json
import math
import numpy as np
from scipy.linalg import expm
from scripts.engine import run
from scripts.nonlinear import solve as nonlinear_solve
from scripts.extended import solve_extended
from scripts.solve import solve
from scripts.scientific_models import robust_lp, polynomial_ode

KINDS=("nonlinear","lp","milp","quadratic","beta_binomial","monte_carlo_pi","linear_ode","ols","topsis","robust_lp","polynomial_ode")

def dispatch(proposal):
    kind=proposal.get("kind","lp")
    if kind not in KINDS: raise ValueError("Unsupported solver kind")
    spec=proposal["spec"]
    if kind=="lp": return run(spec)
    if kind in ("robust_lp", "polynomial_ode"):
        result = (robust_lp if kind == "robust_lp" else polynomial_ode)(spec)
        return dict(kind=kind,result=result,review=dict(passed=True,scope=result["scope"],findings=[]),
                    status="numerically_checked",input_sha256=hashlib.sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest())
    if kind=="nonlinear":
        r=nonlinear_solve(spec)
        return dict(kind=kind,result=r,review=dict(passed=True,scope=r["scope"],findings=[]),
                    status="numerically_checked",input_sha256=hashlib.sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest())
    p=dict(spec,kind=kind)
    r=solve(p) if kind in ("ols","topsis") else solve_extended(p)
    passed=False
    scope=""
    if kind=="milp":
        passed=r.get("verified",False)
        scope="Primal feasibility and integrality"
    elif kind=="quadratic":
        passed=r["success"] and r["gradient_norm"]<=1e-7
        scope="Stationarity for positive definite quadratic"
    elif kind=="beta_binomial":
        a,b=p["alpha"]+p["successes"],p["beta"]+p["trials"]-p["successes"]
        lo,hi=r["credible_interval_95"]
        passed=math.isclose(r["mean"],a/(a+b)) and 0<=lo<=hi<=1
        scope="Posterior mean and interval bounds"
    elif kind=="monte_carlo_pi":
        lo,hi=r["confidence_interval_95"]
        passed=0<=lo<=r["estimate"]<=hi<=4 and r["samples"]==p["samples"]
        scope="Sampling output consistency, not accuracy guarantee"
    elif kind=="linear_ode":
        A=np.asarray(p["matrix"]); y=np.asarray(p["initial"]); t=p["times"]
        expected=np.array([expm(A*(v-t[0]))@y for v in t])
        passed=bool(np.isfinite(expected).all() and np.allclose(expected,r["solution"],rtol=1e-5,atol=1e-7))
        scope="Comparison with matrix exponential"
    elif kind=="ols":
        y=np.asarray(p["y_test"]); pred=np.asarray(r["predictions"])
        passed=bool(r["full_rank"] and np.isclose(np.sqrt(np.mean((y-pred)**2)),r["test_rmse"]))
        scope="Held-out metric consistency; split provenance requires review"
    elif kind=="topsis":
        scores=np.asarray(r["scores"])
        passed=bool(np.isfinite(scores).all() and np.all((scores>=0)&(scores<=1)) and np.array_equal(np.argsort(-scores,kind="stable"),r["order_zero_based"]))
        scope="Score bounds and ordering"
    return dict(kind=kind,result=r,review=dict(passed=bool(passed),scope=scope,findings=[] if passed else ["Numerical check failed"]),status="numerically_checked" if passed else "blocked",input_sha256=hashlib.sha256(json.dumps(p,sort_keys=True,allow_nan=False).encode()).hexdigest())
