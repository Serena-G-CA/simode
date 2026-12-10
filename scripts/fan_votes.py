"""Partial identification of fan shares under the percentage rule (MCM 2026 C)."""
import math
import numpy as np
from scipy.optimize import linprog
from scipy.stats import rankdata

def infer(scores, eliminated):
    s=np.asarray(scores,float)
    n=len(s)
    if s.ndim!=1 or not 2<=n<=30 or not np.isfinite(s).all() or np.any(s<=0):
        raise ValueError("Invalid positive judge totals")
    if type(eliminated)!=int or not 0<=eliminated<n: raise ValueError("Invalid elimination index")
    j=s/s.sum()
    # Every survivor's combined percentage must be at least the eliminated person's.
    A=[]; b=[]
    for i in range(n):
        if i==eliminated: continue
        row=np.zeros(n); row[eliminated]=1; row[i]=-1
        A.append(row); b.append(j[i]-j[eliminated])
    def lp(c):
        r=linprog(c,A_ub=A,b_ub=b,A_eq=[np.ones(n)],b_eq=[1],bounds=[(0,1)]*n,method="highs")
        if not r.success: raise ValueError("No feasible fan shares")
        return r.x
    witnesses=[]; limits=[]
    for i in range(n):
        c=np.eye(n)[i]; lo=lp(c); hi=lp(-c)
        witnesses.extend([lo,hi]); limits.append([float(lo[i]),float(hi[i])])
    p=np.mean(witnesses,axis=0)
    combined=j+p
    if abs(p.sum()-1)>1e-7 or np.min(p)<-1e-7 or combined[eliminated]>combined.min()+1e-7:
        raise ValueError("Feasibility check failed")
    ranks=rankdata(-s,method="average")+rankdata(-p,method="average")
    return dict(fan_share=p.tolist(),identification_bounds=limits,judge_share=j.tolist(),
                combined_percentage=combined.tolist(),percentage_bottom=np.flatnonzero(np.isclose(combined,combined.min(),atol=1e-9,rtol=0)).tolist(),
                rank_bottom=np.flatnonzero(ranks==ranks.max()).tolist(),
                scope="Retrospective percentage-rule feasible set, single elimination; representative average of LP witnesses, not observed votes, confidence intervals or out-of-sample predictions.")
