"""Frozen public-series component benchmark, not a contest or agent ranking."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from scripts.experiment_tree import search
from scripts.data_engine import fit,predict
from benchmarks.heldout import score

DATA=Path(__file__).resolve().parent/"fixtures"/"sunspots.csv"
SHA256="f67889b1d9002cd5227f0e0ef54e35b419cdd85a31279adef6f73fb41e5c0a9b"

def run(raw):
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=SHA256: raise ValueError("Unexpected public dataset checksum")
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    years=[int(r["YEAR"]) for r in rows]
    if years!=list(range(1700,2009)): raise ValueError("Unexpected year sequence")
    values=np.asarray([float(r["SUNACTIVITY"]) for r in rows])
    lag=11
    X=np.asarray([values[i-lag:i][::-1] for i in range(lag,len(values))])
    y=values[lag:]
    train,validation,calibration,test=158,55,30,55
    cut=train+validation
    assert len(y)==cut+calibration+test
    r=search(X,y,train,validation,calibration,budget=96,policy="legacy_v1")
    # Fixed ridge baseline; same fit rows as tree. Rolling one-step forecasts
    # assume preceding observed outcomes are available to all candidates.
    ridge=predict(fit(X[:cut],y[:cut],1.),X[-test:])
    ids=years[-test:]
    def encode(field,vs):
        buf=io.StringIO()
        writer=csv.writer(buf,lineterminator="\n")
        writer.writerow(["id",field]); writer.writerows(zip(ids,vs))
        return buf.getvalue().encode()
    truth=encode("actual",y[-test:])
    submissions={name:encode("prediction",pred) for name,pred in
                 [("tree",r["predictions"]),("persistence",X[-test:,0]),("ridge_alpha_1",ridge)]}
    independent=score(truth,submissions)
    if not np.isclose(independent["scores"]["tree"]["mae"],r["test_mae"]):
        raise ValueError("Independent score mismatch")
    return dict(dataset_sha256=digest,split=[train,validation,calibration,test],
                years_test=[ids[0],ids[-1]],budget=96,policy="legacy_v1",selected_terms=r["selected_terms"],
                observed_coverage=r["observed_coverage"],evaluated_candidates=r["evaluated_candidates"],
                independent=independent,scope="Public sunspots; rolling one-step component comparison, not a blind agent or full MCM evaluation.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv",type=Path,default=DATA)
    a=p.parse_args()
    print(json.dumps(run(a.csv.read_bytes()),indent=2,allow_nan=False))
