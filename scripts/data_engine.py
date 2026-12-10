"""Leakage-aware tabular regression, chronological or seeded random holdout."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

def read_csv(path, target, features):
    if not features or len(set(features)) != len(features) or target in features:
        raise ValueError("Select unique predictors excluding the target")
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Missing or duplicate headers")
        if not set([target]+features).issubset(reader.fieldnames):
            raise ValueError("Unknown columns")
        rows = list(reader)
        if any(None in r or any(v is None for v in r.values()) for r in rows):
            raise ValueError("Malformed CSV row")
    def value(s):
        if s is None or not s.strip():
            return np.nan
        v = float(s)
        if not np.isfinite(v):
            raise ValueError("Nonfinite input")
        return v
    X = np.array([[value(r[k]) for k in features] for r in rows])
    y = np.array([value(r[target]) for r in rows])
    if not np.isfinite(y).all():
        raise ValueError("Missing target values")
    return X, y

def read_checked(path, target, features, expected=None):
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected is not None and before != expected:
        raise ValueError("Input changed since preflight")
    X, y = read_csv(path, target, features)
    if hashlib.sha256(path.read_bytes()).hexdigest() != before:
        raise ValueError("Input changed during read")
    return X, y, before


def fit(X, y, penalty):
    if np.isnan(X).all(axis=0).any():
        raise ValueError("Predictor entirely missing in training")
    median = np.nanmedian(X, axis=0)
    z = np.where(np.isnan(X), median, X)
    mean, scale = z.mean(axis=0), z.std(axis=0)
    scale[scale == 0] = 1
    z = (z-mean)/scale
    if penalty is None:
        w = np.zeros(z.shape[1])
    elif penalty == 0:
        w = np.linalg.lstsq(z, y-y.mean(), rcond=None)[0]
    else:
        w = np.linalg.solve(z.T@z+penalty*np.eye(z.shape[1]), z.T@(y-y.mean()))
    return median, mean, scale, w, float(y.mean())

def predict(model, X):
    median, mean, scale, w, intercept = model
    return (np.where(np.isnan(X), median, X)-mean)/scale@w+intercept

def metrics(y, p):
    e = y-p
    return dict(mae=float(np.mean(abs(e))), rmse=float(np.sqrt(np.mean(e**2))))

def evaluate(X, y, mode="chronological", seed=42, bootstrap=1000):
    X, y = np.asarray(X,float), np.asarray(y,float)
    if X.ndim != 2 or y.ndim != 1 or len(y) != len(X) or len(y)<30 or not X.shape[1]:
        raise ValueError("At least 30 aligned rows required")
    if np.isinf(X).any() or not np.isfinite(y).all():
        raise ValueError("Nonfinite input")
    if mode not in ("chronological","iid") or not 0<=bootstrap<=10000:
        raise ValueError("Invalid evaluation configuration")
    rng = np.random.default_rng(seed)
    idx = np.arange(len(y))
    if mode == "iid":
        rng.shuffle(idx)
    a,b = int(.6*len(y)),int(.8*len(y))
    train,val,test = idx[:a],idx[a:b],idx[b:]
    candidates = [("mean",None),("ols",0.),("ridge_0.1",.1),("ridge_1",1.),("ridge_10",10.),("ridge_100",100.)]
    scores = {}
    for name, penalty in candidates:
        scores[name] = metrics(y[val],predict(fit(X[train],y[train],penalty),X[val]))
    name,penalty = min(candidates,key=lambda item:scores[item[0]]["mae"])
    development = np.concatenate((train,val))
    model = fit(X[development],y[development],penalty)
    p = predict(model,X[test])
    baseline = predict(fit(X[development],y[development],None),X[test])
    # Paired loss differences; IID bootstrap only when exchangeability is assumed.
    delta = abs(y[test]-baseline)-abs(y[test]-p)
    ci = None
    if mode == "iid" and bootstrap:
        draws = [float(rng.choice(delta,len(delta),replace=True).mean()) for _ in range(bootstrap)]
        ci = np.quantile(draws,[.025,.975]).tolist()
    # Descriptive perturbation, not a causal effect.
    sensitivity = []
    for j in range(X.shape[1]):
        altered = X[test].copy()
        altered[:,j] = model[0][j]
        sensitivity.append(metrics(y[test],predict(model,altered))["mae"]-metrics(y[test],p)["mae"])
    return dict(mode=mode,seed=seed,selected=name,validation=scores,test=metrics(y[test],p),
                baseline_test=metrics(y[test],baseline),paired_mae_gain=float(delta.mean()),
                iid_bootstrap_ci=ci,missing_train=np.isnan(X[train]).sum(axis=0).tolist(),
                train_indices=train.tolist(),validation_indices=val.tolist(),test_indices=test.tolist(),
                predictions=p.tolist(),actual=y[test].tolist(),median_replacement_mae_change=sensitivity)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--target",required=True)
    ap.add_argument("--features",nargs="+",required=True)
    ap.add_argument("--mode",choices=["chronological","iid"],default="chronological")
    ap.add_argument("--seed",type=int,default=42)
    a=ap.parse_args()
    X,y,before=read_checked(a.csv,a.target,a.features)
    r=evaluate(X,y,a.mode,a.seed)
    r.update(input_sha256=before,target=a.target,features=a.features)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/"metrics.json").write_text(json.dumps(r,indent=2,allow_nan=False),encoding="utf-8")
    with (a.output/"predictions.csv").open("w",newline="") as f:
        w=csv.writer(f); w.writerow(["row_index","actual","prediction"])
        w.writerows(zip(r["test_indices"],r["actual"],r["predictions"]))
    lines=["# Held-out regression report","",f"Selected model: {r['selected']}",f"Split: {r['mode']}",
           "",f"Test MAE: {r['test']['mae']:.6g}",f"Test RMSE: {r['test']['rmse']:.6g}",
           f"Mean baseline MAE: {r['baseline_test']['mae']:.6g}","",
           "Features and split policy must be specified before inspecting test outcomes.",
           "Chronological mode assumes input row order is time order; it does not establish forecast availability.",
           "Median replacement sensitivity is descriptive, not causal.",
           "IID bootstrap assumes exchangeable test rows; no interval is reported for chronological data."]
    (a.output/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots()
    ax.scatter(r["actual"],r["predictions"],s=12)
    lo=min(r["actual"]+r["predictions"]); hi=max(r["actual"]+r["predictions"])
    ax.plot([lo,hi],[lo,hi],linestyle="--")
    ax.set(xlabel="Observed",ylabel="Predicted",title="Held-out predictions")
    fig.tight_layout(); fig.savefig(a.output/"predictions.pdf"); plt.close(fig)

if __name__=="__main__":
    main()
