"""Independently recompute conditional elimination scores from official CSV and predictions."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from benchmarks.stars_predict import parse, evaluate


def score(raw, submission, validation_end=29):
    events,seasons,_=parse(raw)
    if seasons!=set(range(1,35)):
        raise ValueError("Official benchmark requires all 34 seasons")
    truth={(s,w):(names,names[y]) for s,w,names,_,y in events if s>validation_end}
    if not truth:
        raise ValueError("Empty holdout")
    scores={}
    if set(submission)!={"current_score","score_history","uniform"}:
        raise ValueError("Require frozen baseline and candidate families")
    for model,rows in submission.items():
        pred={}
        for row in rows:
            key=(row["season"],row["week"])
            if key in pred or key not in truth:
                raise ValueError("Unexpected or duplicate event")
            names,actual=truth[key]
            p=row["probabilities"]
            if row["contestants"]!=names or len(p)!=len(names) or not all(
                    type(v) in (float,int) and math.isfinite(v) and 0<=v<=1 for v in p) or not math.isclose(sum(p),1,abs_tol=1e-8):
                raise ValueError("Invalid probability vector or contestant alignment")
            k=names.index(actual)
            peak=max(p)
            ties=[i for i,v in enumerate(p) if math.isclose(v,peak,rel_tol=1e-10,abs_tol=1e-12)]
            pred[key]=(-math.log(max(p[k],1e-15)),sum((v-(i==k))**2 for i,v in enumerate(p)),
                       float(k in ties)/len(ties))
        if set(pred)!=set(truth):
            raise ValueError("Missing holdout event")
        scores[model]={metric:math.fsum(x[i] for x in pred.values())/len(truth)
                       for i,metric in enumerate(("log_loss","brier","top1"))}
    return {"events":len(truth),"input_sha256":hashlib.sha256(raw).hexdigest(),"scores":scores,
            "submission_sha256":hashlib.sha256(json.dumps(submission,sort_keys=True,allow_nan=False).encode()).hexdigest(),
            "scope":"Official MCM 2026 C conditional elimination component; shared official-data parser, separate metric implementation. Not full contest scoring."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    raw=a.csv.read_bytes()
    result=evaluate(raw)
    predictions={k:[{f:w[f] for f in ("season","week","contestants","probabilities")}
                    for w in v["test"]["weeks"]] for k,v in result["models"].items()}
    a.output.mkdir(parents=True,exist_ok=False)
    for name,obj in [("model.json",result),("predictions.json",predictions)]:
        (a.output/name).write_text(json.dumps(obj,indent=2,allow_nan=False))
    scored=score(raw,json.loads((a.output/"predictions.json").read_text()))
    for k,metrics in scored["scores"].items():
        for m,v in metrics.items():
            if not math.isclose(v,result["models"][k]["test"][m],abs_tol=1e-10):
                raise ValueError("Independent metric mismatch")
    (a.output/"scores.json").write_text(json.dumps(scored,indent=2,allow_nan=False))
    print(json.dumps(scored,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
