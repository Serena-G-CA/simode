"""Independent regression scoring from frozen answer-key and submission CSVs.

The evaluator does not run the candidate and is not a security boundary.
Keep answer keys outside the agent workspace. Do not tune on reported test scores.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

def read(raw,field):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields=reader.fieldnames or []
    if fields.count("id")!=1 or fields.count(field)!=1 or len(fields)!=len(set(fields)):
        raise ValueError("Expected unique id and "+field+" columns")
    result={}
    for r in reader:
        if None in r or any(v is None for v in r.values()): raise ValueError("Malformed CSV")
        key=r["id"].strip()
        value=float(r[field])
        if not key or key in result or not math.isfinite(value): raise ValueError("Invalid ID or value")
        result[key]=value
    if not result: raise ValueError("Empty CSV")
    return result

def score(answer, submissions):
    truth=read(answer,"actual")
    reports={}
    for label,raw in submissions.items():
        pred=read(raw,"prediction")
        if pred.keys()!=truth.keys(): raise ValueError("Submission IDs do not match answer key")
        errors=[abs(pred[k]-truth[k]) for k in truth]
        mae=math.fsum(errors)/len(errors)
        rmse=math.sqrt(math.fsum(e*e for e in errors)/len(errors))
        if not math.isfinite(mae) or not math.isfinite(rmse): raise ValueError("Nonfinite score")
        reports[label]=dict(mae=mae,rmse=rmse,submission_sha256=hashlib.sha256(raw).hexdigest())
    return dict(n=len(truth),answer_sha256=hashlib.sha256(answer).hexdigest(),scores=reports,
                scope="Numerical regression scoring only; no full contest quality or budget equivalence claim.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("answer",type=Path); p.add_argument("submissions",nargs="+",type=Path)
    p.add_argument("--answer-sha256",required=True)
    a=p.parse_args(); raw=a.answer.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=a.answer_sha256: raise ValueError("Answer key changed")
    print(json.dumps(score(raw,{str(i):f.read_bytes() for i,f in enumerate(a.submissions)}),indent=2,allow_nan=False))

if __name__=="__main__": main()
