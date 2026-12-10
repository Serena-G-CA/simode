"""Budgeted experiment loop: typed candidate proposals, validation feedback, sealed test."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scripts.adaptive import _predict
from scripts.data_engine import read_csv

GRID = (
    ("linear", 0), ("linear", .01), ("linear", 1), ("linear", 100),
    ("quadratic", .01), ("quadratic", 1), ("interaction", .01),
    ("interaction", 1), ("huber", .01), ("huber", 1),
    ("knn", 3), ("knn", 7), ("knn", 15),
)
def experiment(X,y,train,validation,calibration,budget=8,coverage=.9,proposer=None):
    X,y=np.asarray(X,float),np.asarray(y,float)
    if X.ndim!=2 or y.shape!=(len(X),) or not 1<=X.shape[1]<=40 or len(y)>5000:
        raise ValueError("Invalid dimensions")
    if np.isinf(X).any() or not np.isfinite(y).all():
        raise ValueError("Nonfinite input")
    if any(type(n)!=int for n in (train,validation,calibration,budget)):
        raise ValueError("Integer split sizes and budget required")
    cut=train+validation; end=cut+calibration
    if min(train,validation,calibration,len(y)-end)<2 or not 1<=budget<=len(GRID):
        raise ValueError("Invalid split or budget")
    if not 0<coverage<1 or math.ceil((calibration+1)*coverage)>calibration:
        raise ValueError("Invalid calibration coverage")
    history=[]; seen=set()
    def predict(fit, target, family, parameter):
        with np.errstate(over="raise",invalid="raise",divide="raise"):
            p=_predict(X[:fit],y[:fit],X[target],family,parameter)
            if not np.isfinite(p).all():
                raise ValueError("Nonfinite predictions")
            return p
    def score(p,actual):
        with np.errstate(over="raise",invalid="raise"):
            v=float(np.mean(abs(p-actual)))
        if not math.isfinite(v): raise ValueError("Nonfinite loss")
        return v
    val=slice(train,cut)
    mean=score(predict(train,val,"mean",0),y[val])
    best=("mean",0); best_score=mean
    for i in range(budget):
        available=[list(c) for c in GRID if c not in seen]
        if proposer is None:
            # Deterministic schedule; it does not pretend to be a model-generated experiment.
            proposal={"family":available[0][0],"parameter":available[0][1]}
        else:
            # No raw data, calibration outcomes or test metrics leave this boundary.
            payload=dict(available=available,history=json.loads(json.dumps(history)),
                         training_rows=train,features=X.shape[1],baseline_validation_mae=mean)
            try:
                proposal=proposer("Choose one available [family, parameter]. Return JSON with family and parameter only. Use validation feedback to revise; never request test results.",payload)
            except (ValueError,TypeError,KeyError,OSError,TimeoutError) as exc:
                history.append(dict(attempt=i+1,status="proposal_failed",reason=type(exc).__name__))
                continue
        if not isinstance(proposal,dict) or not isinstance(proposal.get("family"),str) or type(proposal.get("parameter")) not in (int,float):
            history.append(dict(attempt=i+1,status="rejected",reason="Malformed proposal"))
            continue
        candidate=(proposal["family"],proposal["parameter"])
        if candidate not in GRID or candidate in seen:
            history.append(dict(attempt=i+1,status="rejected",reason="Unknown or repeated candidate"))
            continue
        seen.add(candidate)
        family,parameter=candidate
        record=dict(attempt=i+1,family=family,parameter=parameter)
        try:
            loss=score(predict(train,val,family,parameter),y[val])
            record.update(status="evaluated",validation_mae=loss,improved=loss<best_score)
            if loss<best_score:
                best,best_score=candidate,loss
        except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
            record.update(status="failed",reason=type(exc).__name__)
        history.append(record)
    # Freeze before accessing any calibration or test labels. No fallback based on test.
    pc=predict(cut,slice(cut,end),*best)
    residuals=abs(pc-y[cut:end])
    radius=float(np.sort(residuals)[math.ceil((calibration+1)*coverage)-1])
    p=predict(cut,slice(end,None),*best)
    baseline=predict(cut,slice(end,None),"mean",0)
    lo,hi=p-radius,p+radius
    actual=y[end:]
    if not np.isfinite(np.r_[radius,lo,hi]).all(): raise ValueError("Nonfinite intervals")
    return dict(selected=best[0],parameter=best[1],validation_mae=best_score,
        baseline_validation_mae=mean,test_mae=score(p,actual),baseline_mae=score(baseline,actual),
        predictions=p.tolist(),actual=actual.tolist(),baseline_predictions=baseline.tolist(),
        lower=lo.tolist(),upper=hi.tolist(),interval_radius=radius,nominal_coverage=coverage,
        observed_coverage=float(np.mean((lo<=actual)&(actual<=hi))),
        attempts=history,attempt_budget=budget,evaluated_candidates=sum(r["status"]=="evaluated" for r in history),
        split=[train,validation,calibration,len(actual)],proposal_source="external" if proposer else "fixed_grid",
        scope="Chronological experiment; residual intervals are descriptive. No guarantee of future coverage.")

def run_cli(runner, description, budget, policies=()):
    parser=argparse.ArgumentParser(description=description)
    parser.add_argument("csv",type=Path); parser.add_argument("output",type=Path)
    parser.add_argument("--target",required=True); parser.add_argument("--features",nargs="+",required=True)
    for name in ("train","validation","calibration"):
        parser.add_argument("--"+name,type=int,required=True)
    parser.add_argument("--budget",type=int,default=budget)
    parser.add_argument("--agent",action="store_true",help="Opt in to sending validation summaries to configured builder")
    if policies:
        parser.add_argument("--policy",choices=policies,default=policies[0])
    a=parser.parse_args()
    raw=a.csv.read_bytes()
    X,y=read_csv(a.csv,a.target,a.features)
    if a.csv.read_bytes()!=raw: raise ValueError("Input changed during read")
    client=None
    if a.agent:
        from scripts.runtime import Client
        client=Client("builder")
    options={"policy":a.policy} if policies else {}
    result=runner(X,y,a.train,a.validation,a.calibration,a.budget,proposer=client,**options)
    result.update(input_sha256=hashlib.sha256(raw).hexdigest(),target=a.target,features=a.features)
    with a.output.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)

def main():
    run_cli(experiment,__doc__,8)

if __name__=="__main__":
    main()
