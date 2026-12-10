"""2023 MCM C: independent distribution-prediction component, no oracle inputs."""
import argparse
from datetime import date, datetime
import hashlib
import json
import re
from pathlib import Path
import numpy as np
from openpyxl import load_workbook

TARGET_DATE=date(2023,3,1)
TARGET_WORD="eerie"
SCOPE="Distribution component only; not a complete contest submission."

def load(path):
    book=load_workbook(path,read_only=True,data_only=True)
    rows,skipped=[],0
    try:
        for sheet in book:
            header=None
            for row in sheet.iter_rows(values_only=True):
                if header is None:
                    labels=[" ".join(str(v or "").lower().split()) for v in row]
                    if "date" not in labels or "word" not in labels:
                        continue
                    try:
                        cols=[next(i for i,s in enumerate(labels) if re.match(r"^"+str(k)+r"\s*tr",s)) for k in range(1,7)]
                        cols.append(next(i for i,s in enumerate(labels) if re.match(r"^7\s",s) or s in ("x","(x)")))
                    except StopIteration:
                        continue
                    header=(labels.index("date"),labels.index("word"),cols)
                    continue
                d,w,c=header
                if not any(v is not None for v in row):
                    continue
                try:
                    day=row[d]
                    if isinstance(day,datetime): day=day.date()
                    elif isinstance(day,str):
                        try: day=date.fromisoformat(day.strip())
                        except ValueError: day=datetime.strptime(day.strip(),"%m/%d/%Y").date()
                    word=str(row[w]).strip().lower()
                    p=np.asarray([row[j] for j in c],float)
                    total=float(p.sum())
                    if not isinstance(day,date) or not re.fullmatch(r"[a-z]{5}",word) or not np.isfinite(p).all() or (p<0).any() or not (90<=total<=110 or .9<=total<=1.1):
                        raise ValueError("Invalid observation")
                    rows.append((day,word,p/total))
                except (ValueError,TypeError,IndexError,OverflowError):
                    skipped+=1
    finally:
        book.close()
    rows.sort(key=lambda r:r[0])
    if len(rows)<100 or len({r[0] for r in rows})!=len(rows):
        raise ValueError("Expected >=100 unique daily observations")
    return rows,skipped

def features(rows,origin,with_time):
    vals=[]
    for day,w in rows:
        counts=[w.count(chr(97+i)) for i in range(26)]
        vals.append(counts+[len(set(w)),sum(w.count(v) for v in "aeiou")]+
                    ([(day-origin).days/365] if with_time else []))
    return np.asarray(vals,float)

def fit(rows,kind,alpha):
    y=np.asarray([r[2] for r in rows])
    if kind=="mean":
        avg=y.mean(axis=0)
        return lambda inputs:np.tile(avg,(len(inputs),1))
    origin=rows[0][0]
    x=features([(d,w) for d,w,_ in rows],origin,kind=="word_time")
    mu=x.mean(axis=0)
    sd=x.std(axis=0)
    sd[sd<1e-10]=1
    z=np.log(np.maximum(y,1e-4))
    z-=z.mean(axis=1,keepdims=True)
    intercept=z.mean(axis=0)
    x=(x-mu)/sd
    coef=np.linalg.solve(x.T@x+alpha*np.eye(x.shape[1]),x.T@(z-intercept))
    def predict(inputs):
        logits=intercept+(features(inputs,origin,kind=="word_time")-mu)/sd@coef
        p=np.exp(logits-logits.max(axis=1,keepdims=True))
        return p/p.sum(axis=1,keepdims=True)
    return predict

def evaluate(predict,rows):
    p=predict([(d,w) for d,w,_ in rows])
    y=np.asarray([r[2] for r in rows])
    return {"mean_total_variation":float(.5*np.abs(p-y).sum(axis=1).mean()),
            "mean_absolute_percentage_error_points":float(100*np.abs(p-y).mean()),
            "rows":len(rows)}

def run(rows,skipped=0):
    n=len(rows)
    a,b=int(.6*n),int(.8*n)
    if a<30 or b-a<10 or n-b<10 or rows[-1][0]>=TARGET_DATE:
        raise ValueError("Invalid chronological split or future target")
    train,val,test=rows[:a],rows[a:b],rows[b:]
    candidates=[("mean",0.)]+[(kind,alpha) for kind in ("word","word_time") for alpha in (1.,10.,100.)]
    trials=[]
    for kind,alpha in candidates:
        metrics=evaluate(fit(train,kind,alpha),val)
        trials.append({"kind":kind,"alpha":alpha,**metrics})
    selected=min(trials,key=lambda r:r["mean_total_variation"])
    # Hyperparameters frozen; refit only on train + validation, never test.
    chosen=fit(rows[:b],selected["kind"],selected["alpha"])
    baseline=fit(rows[:b],"mean",0.)
    result=lambda p:{"paper_targets":{"eerie_distribution_pct":(100*p([(TARGET_DATE,TARGET_WORD)])[0]).tolist()},
                     "reproduction_scope":SCOPE}
    holdout={"selected":evaluate(chosen,test),"baseline":evaluate(baseline,test)}
    gain=holdout["baseline"]["mean_total_variation"]-holdout["selected"]["mean_total_variation"]
    return result(chosen),result(baseline),{"scope":SCOPE,"valid_rows":n,"skipped_rows":skipped,
        "split":{"train":len(train),"validation":len(val),"test":len(test),
                 "train_last":train[-1][0].isoformat(),"validation_last":val[-1][0].isoformat(),
                 "test_last":test[-1][0].isoformat()},
        "selection_metric":"validation mean total variation; first candidate wins ties",
        "candidates":trials,"selected":selected,"holdout":holdout,
        "critic":{"holdout_gain":gain,"status":"improved" if gain>0 else "not_improved",
                  "limitations":["One day per word; chronological distribution shift is possible.",
                                 "Target EERIE on 2023-03-01 is out of observed time range.",
                                 "No observed future target labels; not an uncertainty interval or complete paper."],
                  "next_experiment":"Test a new frozen task or split; do not retune this test."}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("xlsx",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    rows,skipped=load(a.xlsx)
    chosen,baseline,report=run(rows,skipped)
    report["input_sha256"]=hashlib.sha256(a.xlsx.read_bytes()).hexdigest()
    a.output.mkdir(parents=True,exist_ok=False)
    for name,obj in [("selected.json",chosen),("baseline.json",baseline),("diagnostics.json",report)]:
        (a.output/name).write_text(json.dumps(obj,indent=2,allow_nan=False))
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
