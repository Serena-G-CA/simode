"""Bounded symbolic expression discovery with explicit complexity and frozen validation."""
import math
import numpy as np
from scripts.pareto import frontier

UNARY={"sin":np.sin,"cos":np.cos,"square":np.square,"log":np.log,"sqrt":np.sqrt}
BINARY={"add":np.add,"sub":np.subtract,"mul":np.multiply,"div":np.divide}


def complexity(t):
    return 1 if t[0]=="x" else 1+sum(complexity(c) for c in t[1:])


def feature(t,X):
    op=t[0]
    if op=="x":
        return X[:,t[1]]
    args=[feature(c,X) for c in t[1:]]
    with np.errstate(all="raise"):
        y=(UNARY if op in UNARY else BINARY)[op](*args)
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite expression")
    return y


def formula(t):
    if t[0]=="x":
        return "x"+str(t[1])
    if t[0] in BINARY:
        return "("+formula(t[1])+{"add":"+","sub":"-","mul":"*","div":"/"}[t[0]]+formula(t[2])+")"
    return t[0]+"("+formula(t[1])+")"


def fit(t,X,y,T):
    a,b=feature(t,X),feature(t,T)
    A=np.column_stack([np.ones(len(a)),a])
    w,_,rank,_=np.linalg.lstsq(A,y,rcond=None)
    if rank!=2:
        raise ValueError("Degenerate expression")
    pred=w[0]+w[1]*b
    if not np.isfinite(pred).all():
        raise ValueError("Nonfinite prediction")
    return w,pred


def search(X,y,train,validation,budget=128,max_nodes=7,beam=8,relative_slack=.01):
    X,y=np.asarray(X,float),np.asarray(y,float)
    if X.ndim!=2 or y.shape!=(len(X),) or not 1<=X.shape[1]<=8 or len(y)>10000 or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("Invalid finite numeric dataset")
    if any(type(v) is not int for v in (train,validation,budget,max_nodes,beam)) or min(train,validation,len(y)-train-validation)<3 or not 1<=budget<=512 or not 1<=max_nodes<=9 or not 1<=beam<=16 or not 0<=relative_slack<=.2:
        raise ValueError("Invalid search protocol")
    cut=train+validation
    atoms=[("x",i) for i in range(X.shape[1])]
    mean=float(np.mean(y[:train]))
    base=float(np.mean(abs(y[train:cut]-mean)))
    records=[{"id":0,"tree":None,"complexity":1,"validation_mae":base,"coefficients":[mean],"formula":"constant"}]
    seen=set()
    queue=list(atoms)
    attempts=0
    failed=0
    while queue and attempts<budget:
        batch=queue
        queue=[]
        for t in batch:
            if attempts>=budget:
                break
            if t in seen or complexity(t)>max_nodes:
                continue
            seen.add(t)
            attempts+=1
            try:
                w,p=fit(t,X[:train],y[:train],X[train:cut])
                loss=float(np.mean(abs(p-y[train:cut])))
                if not math.isfinite(loss):
                    raise ValueError("Invalid loss")
                records.append({"id":attempts,"tree":t,"complexity":complexity(t)+3,
                                "validation_mae":loss,"coefficients":w.tolist(),"formula":formula(t)})
            except (ValueError,ArithmeticError,np.linalg.LinAlgError):
                failed+=1
        # Explore promising expressions, not an exhaustive genetic programming engine.
        candidates=sorted((r for r in records if r["tree"] is not None),
                          key=lambda r:(r["validation_mae"],r["complexity"],r["id"]))[:beam]
        pool=list(dict.fromkeys(atoms+[r["tree"] for r in candidates]))
        for t in pool:
            queue.extend((op,t) for op in UNARY)
            for u in pool:
                for op in BINARY:
                    if op in ("add","mul") and repr(t)>repr(u):
                        continue
                    queue.append((op,t,u))
        queue=sorted(set(t for t in queue if t not in seen and complexity(t)<=max_nodes),
                     key=lambda t:(complexity(t),repr(t)))
    front=frontier(records,("complexity","validation_mae"))
    best=min(p["validation_mae"] for p in front)
    threshold=best+relative_slack*base+1e-12
    winner=min((p for p in front if p["validation_mae"]<=threshold),
               key=lambda p:(p["complexity"],p["validation_mae"],p["id"]))
    # No refitting or retrying on holdout: the selected training coefficients remain frozen.
    t=winner["tree"]
    pred=np.full(len(y)-cut,winner["coefficients"][0]) if t is None else (
        winner["coefficients"][0]+winner["coefficients"][1]*feature(t,X[cut:]))
    if not np.isfinite(pred).all():
        raise ValueError("Frozen expression failed on holdout; no fallback selection")
    return {"selected":winner,"frontier":front,"attempts":attempts,"failed":failed,
            "split":[train,validation,len(y)-cut],"test_mae":float(np.mean(abs(pred-y[cut:]))),
            "baseline_test_mae":float(np.mean(abs(mean-y[cut:]))),"predictions":pred.tolist(),
            "scope":"Bounded deterministic affine expression trees with validation-only selection. Not PySR genetic search or proof of physical law."}
