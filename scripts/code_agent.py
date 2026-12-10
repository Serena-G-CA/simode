"""Budgeted code proposal/repair for numeric regression with independent scoring.

The proposer receives schema, previous source and validation summaries only.
Docker receives the fitting data and unlabeled query features, never query labels.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts.sandbox import DockerRunner,ExecutionError,MAX_CODE
from scripts.data_engine import read_csv
from scripts.modeling_library import retrieve

INSTRUCTION=("Return JSON with code (Python source defining predict(train_x, train_y, query_x)) "
             "and rationale (short string). Inputs are numeric lists; output one finite number per query row. "
             "Use only installed libraries; no network, subprocesses, files or extra output. "
             "Use validation summaries to improve or repair; no test information is available.")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def write(path,obj):
    with path.open("x",encoding="utf-8") as f:
        json.dump(obj,f,indent=2,allow_nan=False)

def checked(runner,source,X,y,Q):
    values=runner(source,X.tolist(),y.tolist(),Q.tolist())
    if not isinstance(values,list) or len(values)!=len(Q):
        raise ExecutionError("prediction_shape")
    if any(type(v) not in (int,float) for v in values):
        raise ExecutionError("prediction_type")
    try:
        p=np.asarray(values,float)
    except (ValueError,OverflowError) as exc:
        raise ExecutionError("prediction_type") from exc
    if not np.isfinite(p).all(): raise ExecutionError("prediction_nonfinite")
    return p

def loss(p,y):
    with np.errstate(over="raise",invalid="raise"):
        value=float(np.mean(abs(p-y)))
    if not np.isfinite(value): raise ExecutionError("nonfinite_loss")
    return value

def run(X,y,train,validation,budget,proposer,runner,output):
    X,y=np.asarray(X,float),np.asarray(y,float)
    if X.ndim!=2 or y.shape!=(len(X),) or not 1<=X.shape[1]<=40 or len(y)>5000:
        raise ValueError("Invalid numeric regression dimensions")
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("Code agent requires finite data; preprocess explicitly")
    if any(type(v) is not int for v in (train,validation,budget)) or not 1<=budget<=12:
        raise ValueError("Invalid attempt budget or split")
    cut=train+validation
    if min(train,validation,len(y)-cut)<2: raise ValueError("Invalid split")
    output=Path(output); output.mkdir(parents=True,exist_ok=False)
    write(output/"protocol.json",dict(split=[train,validation,len(y)-cut],budget=budget,
        width=X.shape[1],image_id=getattr(runner,"image_id",None),
        selection="minimum validation MAE; ties favor earlier attempt",
        method_cards=retrieve("numeric regression prediction nonlinear interactions")))
    baseline=loss(np.full(validation,y[:train].mean()),y[train:cut])
    context=dict(width=X.shape[1],training_rows=train,validation_rows=validation,
                 baseline_validation_mae=baseline)
    def validate(source):
        return loss(checked(runner,source,X[:train],y[:train],X[train:cut]),y[train:cut])
    def test(source):
        p=checked(runner,source,X[:cut],y[:cut],X[cut:])
        return dict(test_mae=loss(p,y[cut:]),baseline_mae=loss(np.full(len(p),y[:cut].mean()),y[cut:]),predictions=p.tolist())
    return search_code(INSTRUCTION,context,budget,proposer,validate,test,output,
                       "validation_mae","Regression component; generated code is untrusted, review required. No full contest or external agent claim.")

def search_code(instruction,context,budget,proposer,validate,test,output,metric,scope):
    """One budgeted proposal/selection loop for every generated-code domain.

    Only validation diagnostics go back to the proposer. Test runs once.
    The caller supplies trusted scoring callbacks, never candidate metrics.
    """
    if type(budget) is not int or not 1<=budget<=12:
        raise ValueError("Invalid attempt budget")
    nodes=[]; seen=set(); candidates={}
    for i in range(1,budget+1):
        record={"attempt":i}
        try:
            payload=json.loads(json.dumps(dict(context,history=nodes,
                sources=[dict(attempt=k,code=v) for k,v in candidates.items()])))
            proposal=proposer(instruction,payload)
            if not isinstance(proposal,dict): raise ValueError("Invalid proposal")
            source=proposal.get("code"); rationale=proposal.get("rationale","")
            if not isinstance(source,str) or not source.strip() or len(source)>MAX_CODE or not isinstance(rationale,str) or len(rationale)>2000:
                raise ValueError("Invalid source or rationale")
            sha=digest(source.encode())
            record.update(source_sha256=sha,rationale=rationale)
            if sha in seen: raise ValueError("Duplicate source")
            seen.add(sha); candidates[i]=source
            (output/f"{i:02d}.py").write_text(source,encoding="utf-8")
            value=float(validate(source))
            if not np.isfinite(value): raise ExecutionError("nonfinite_loss")
            record.update(status="evaluated",**{metric:value})
        except ExecutionError as exc:
            if str(exc)=="container_cleanup_unconfirmed": raise
            record.update(status="failed",reason=str(exc))
        except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as exc:
            record.update(status="rejected",reason=type(exc).__name__)
        nodes.append(record)
        write(output/f"{i:02d}.json",record)
    valid=[n for n in nodes if n["status"]=="evaluated"]
    result=dict(status="blocked",attempts=nodes,attempt_budget=budget,scope=scope)
    if valid:
        winner=min(valid,key=lambda n:(n[metric],n["attempt"]))
        write(output/"selection.json",winner)
        result.update(selected=winner["attempt"],source_sha256=winner["source_sha256"],**{metric:winner[metric]})
        try:
            result.update(test(candidates[winner["attempt"]]),status="evaluated")
        except (ExecutionError,ValueError,TypeError,KeyError,ArithmeticError) as exc:
            if str(exc)=="container_cleanup_unconfirmed": raise
            result.update(status="blocked",reason=str(exc) if isinstance(exc,ExecutionError) else type(exc).__name__)
    write(output/"summary.json",result)
    return result

def main():
    from scripts.runtime import Client
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path); p.add_argument("output",type=Path)
    p.add_argument("--target",required=True); p.add_argument("--features",nargs="+",required=True)
    p.add_argument("--train",type=int,required=True); p.add_argument("--validation",type=int,required=True)
    p.add_argument("--budget",type=int,default=4); p.add_argument("--image",required=True)
    p.add_argument("--allow-external-model",action="store_true",help="Send source and validation summaries to configured builder")
    a=p.parse_args()
    if not a.allow_external_model: p.error("Explicit external-model opt-in required")
    runner=DockerRunner(a.image)
    raw=a.csv.read_bytes()
    X,y=read_csv(a.csv,a.target,a.features)
    if a.csv.read_bytes()!=raw: raise ValueError("Input changed during read")
    result=run(X,y,a.train,a.validation,a.budget,Client("builder"),runner,a.output)
    write(a.output/"input.json",dict(sha256=digest(raw),target=a.target,features=a.features))
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["status"]=="evaluated" else 1

if __name__=="__main__": raise SystemExit(main())
