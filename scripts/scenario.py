"""Auditable multi-criteria scenario comparison with weight uncertainty."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

def analyze(matrix, weights, directions, draws=2000, concentration=100, seed=42):
    x,w=np.asarray(matrix,float),np.asarray(weights,float)
    if x.ndim!=2 or min(x.shape)<2 or w.shape!=(x.shape[1],) or len(directions)!=x.shape[1]:
        raise ValueError("Invalid decision matrix dimensions")
    if not np.isfinite(x).all() or not np.isfinite(w).all() or np.any(w<=0):
        raise ValueError("Finite matrix and strictly positive weights required")
    if any(d not in ("benefit","cost") for d in directions) or not 1<=draws<=10000 or not 0<concentration<=10000:
        raise ValueError("Invalid scenario configuration")
    w=w/w.sum()
    lo,hi=x.min(axis=0),x.max(axis=0)
    span=hi-lo
    z=(x-lo)/np.where(span==0,1,span)
    z[:,np.array(directions)=="cost"]=1-z[:,np.array(directions)=="cost"]
    z[:,span==0]=0
    nominal=z@w
    rng=np.random.default_rng(seed)
    samples=rng.dirichlet(w*concentration,size=draws)
    scores=z@samples.T
    best=np.isclose(scores,scores.max(axis=0),rtol=0,atol=1e-12)
    shares=(best/best.sum(axis=0)).mean(axis=1)
    rank=np.argsort(-nominal,kind="stable")
    return dict(scores=nominal.tolist(),order_zero_based=rank.tolist(),
                first_place_share=shares.tolist(),score_interval=np.quantile(scores,[.025,.975],axis=1).T.tolist(),
                normalized_weights=w.tolist(),draws=draws,concentration=concentration,seed=seed,
                scope="Weighted min-max utility; shares and intervals reflect assumed Dirichlet weight variation, not empirical probabilities.")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path); ap.add_argument("output",type=Path)
    a=ap.parse_args()
    p=json.loads(a.input.read_text())
    r=analyze(**p)
    r["input_sha256"]=hashlib.sha256(a.input.read_bytes()).hexdigest()
    with a.output.open("x") as f:
        json.dump(r,f,indent=2,allow_nan=False)
if __name__=="__main__":
    main()
