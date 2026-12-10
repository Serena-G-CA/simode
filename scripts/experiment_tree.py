"""Budgeted compositional regression; executable feature grammar, not arbitrary code.

Only training and validation data are available during proposal and selection.
Chronological intervals are descriptive, not distribution-free guarantees.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np

OPS=("linear","square","abs","logabs","hinge","sin","cos","product")
MAX_TERMS=16
POLICIES=("balanced_v2","legacy_v1")

def normalize(terms, width):
    if not isinstance(terms,list) or len(terms)>MAX_TERMS:
        raise ValueError("Expected up to sixteen feature terms")
    checked=[]
    for term in terms:
        if not isinstance(term,(tuple,list)) or not term or term[0] not in OPS:
            raise ValueError("Unknown feature operation")
        op=term[0]
        if len(term)!=(3 if op=="product" else 2):
            raise ValueError("Invalid feature arity")
        if any(type(i) is not int or not 0<=i<width for i in term[1:]):
            raise ValueError("Invalid feature index")
        if op=="product":
            i,j=sorted(term[1:])
            if i==j: raise ValueError("Use square for repeated index")
            term=(op,i,j)
        checked.append(tuple(term))
    if len(set(checked))!=len(checked): raise ValueError("Duplicate feature terms")
    return tuple(sorted(checked))

def _fit_predict(X,y,T,terms,alpha):
    if not terms:
        return np.full(len(T),float(y.mean()))
    used=sorted({i for t in terms for i in t[1:]})
    if np.isnan(X[:,used]).all(axis=0).any():
        raise ValueError("All-missing training feature")
    # Impute/scale only columns used by this candidate, using training rows.
    med=np.zeros(X.shape[1]); scale=np.ones(X.shape[1])
    med[used]=np.nanmedian(X[:,used],axis=0)
    x=np.where(np.isnan(X[:,used]),med[used],X[:,used])
    scale[used]=x.std(axis=0)
    scale[scale==0]=1
    def design(a):
        z=(np.where(np.isnan(a),med,a)-med)/scale
        cols=[]
        for op,i,*rest in terms:
            v=z[:,i]
            if op=="square": v=v*v
            elif op=="abs": v=abs(v)
            elif op=="logabs": v=np.log1p(abs(v))
            elif op=="hinge": v=np.maximum(v,0)
            elif op=="sin": v=np.sin(v)
            elif op=="cos": v=np.cos(v)
            elif op=="product": v=v*z[:,rest[0]]
            cols.append(v)
        return np.column_stack(cols)
    A,B=design(X),design(T)
    mu=A.mean(axis=0); sd=A.std(axis=0); sd[sd==0]=1
    A=(A-mu)/sd; B=(B-mu)/sd
    yc=y-y.mean()
    pen=np.sqrt(alpha)*np.eye(len(terms))
    w=np.linalg.lstsq(np.vstack([A,pen]),np.r_[yc,np.zeros(len(terms))],rcond=None)[0]
    return B@w+y.mean()

def _predict(X,y,T,terms,alpha):
    with np.errstate(over="raise",invalid="raise",divide="raise"):
        p=_fit_predict(X,y,T,terms,alpha)
        if not np.isfinite(p).all(): raise ValueError("Nonfinite prediction")
        return p

def _mae(p,y):
    with np.errstate(over="raise",invalid="raise"):
        v=float(np.mean(abs(p-y)))
    if not math.isfinite(v): raise ValueError("Nonfinite loss")
    return v

def search(X,y,train,validation,calibration,budget=48,coverage=.9,proposer=None,policy="balanced_v2"):
    X,y=np.asarray(X,float),np.asarray(y,float)
    if X.ndim!=2 or y.shape!=(len(X),) or not 1<=X.shape[1]<=16 or len(y)>10000:
        raise ValueError("Expected aligned data, at most 16 features and 10000 rows")
    if np.isinf(X).any() or not np.isfinite(y).all(): raise ValueError("Nonfinite input")
    if any(type(v) is not int for v in (train,validation,calibration,budget)):
        raise ValueError("Integer split sizes and budget required")
    cut=train+validation; end=cut+calibration
    if min(train,validation,calibration,len(y)-end)<2 or not 1<=budget<=256:
        raise ValueError("Invalid split or budget")
    if not 0<coverage<1 or math.ceil((calibration+1)*coverage)>calibration:
        raise ValueError("Invalid calibration coverage")
    if policy not in POLICIES: raise ValueError("Unknown search policy")
    width=X.shape[1]
    if policy=="legacy_v1" and proposer is not None:
        raise ValueError("Legacy policy is only for offline replay")
    atoms=[(op,i) for i in range(width) for op in OPS if op!="product"]
    atoms.extend(("product",i,j) for i in range(width) for j in range(i+1,width))
    alpha=.01
    # Root is the mean; each edge adds or replaces a feature. Frontier ranking uses
    # only validation loss with a small complexity penalty and deterministic ties.
    base=float(y[:train].mean())
    baseline=_mae(np.full(validation,base),y[train:cut])
    nodes=[dict(id=0,parent=None,terms=[],validation_mae=baseline,status="evaluated")]
    visited={()}
    expanded={}
    history=[]
    def score(n):
        return (n["validation_mae"]+baseline*.001*len(n["terms"]),len(n["terms"]),n["id"])
    def next_legacy():
        # First explore individual features, then expand the best promising
        # nodes. Reserve at least half the budget for composition when possible.
        first=min(len(atoms),max(1,budget//2))
        for root_index in range(first):
            candidate=normalize([atoms[root_index]],width)
            if candidate not in visited: return 0,candidate
        parents=sorted((n for n in nodes if n["status"]=="evaluated" and n["terms"] and len(n["terms"])<8),key=score)
        for p in parents:
            terms=tuple(tuple(t) for t in p["terms"])
            start=expanded.get(p["id"],0)
            for k in range(start,len(atoms)):
                expanded[p["id"]]=k+1
                atom=atoms[k]
                if atom in terms: continue
                candidate=normalize(list(terms)+[atom],width)
                if candidate not in visited: return p["id"],candidate
        for atom in atoms:
            candidate=normalize([atom],width)
            if candidate not in visited: return 0,candidate
        return None
    # Seed a complete linear path before nonlinear search when budget permits.
    # Preserve every evaluated parent and charge every fit to the same budget.
    # Rotate through strong frontier nodes instead of exhausting one parent.
    def next_balanced():
        chain=min(width,max(1,budget//3))
        for k in range(1,chain+1):
            candidate=normalize([("linear",i) for i in range(k)],width)
            if candidate not in visited:
                previous=normalize([("linear",i) for i in range(k-1)],width)
                parents=[n for n in nodes if n["status"]=="evaluated" and normalize(n["terms"],width)==previous]
                if parents: return parents[0]["id"],candidate
        # Explore individual transforms across dimensions (operation-major).
        ordered=[(op,i) for op in OPS if op!="product" for i in range(width)]
        ordered.extend(t for t in atoms if t[0]=="product")
        singles=sum(len(n["terms"])==1 for n in nodes)
        if singles < max(1,budget//3):
            for atom in ordered:
                candidate=normalize([atom],width)
                if candidate not in visited: return 0,candidate
        parents=sorted((n for n in nodes if n["status"]=="evaluated" and n["terms"] and len(n["terms"])<MAX_TERMS),key=score)[:6]
        # Prefer empirically useful single terms, then deterministic operation order.
        single_scores={tuple(n["terms"][0]):n["validation_mae"] for n in nodes
                       if n["status"]=="evaluated" and len(n["terms"])==1}
        order=sorted(ordered,key=lambda a:(single_scores.get(a,math.inf),ordered.index(a)))
        counts={n["id"]:0 for n in parents}
        for n in nodes:
            if n["parent"] in counts: counts[n["parent"]]+=1
        for p in sorted(parents,key=lambda n:(counts[n["id"]],score(n))):
            terms=tuple(tuple(t) for t in p["terms"])
            for atom in order:
                if atom in terms: continue
                candidate=normalize(list(terms)+[atom],width)
                if candidate not in visited: return p["id"],candidate
        for atom in ordered:
            candidate=normalize([atom],width)
            if candidate not in visited: return 0,candidate
        return None
    for step in range(1,budget+1):
        if proposer is None:
            candidate=next_legacy() if policy=="legacy_v1" else next_balanced()
            if candidate is None: break
            parent,terms=candidate
        else:
            try:
                payload=dict(width=width,operations=OPS,max_terms=MAX_TERMS,
                             nodes=json.loads(json.dumps(nodes)),attempts=json.loads(json.dumps(history)))
                response=proposer("Propose a new feature model as JSON: parent (evaluated node id), terms (list of [operation,index] or [product,index,index]). Add or replace exactly one term. Use validation feedback only.",payload)
                if not isinstance(response,dict) or type(response.get("parent")) is not int:
                    raise ValueError("Invalid parent")
                parent=response["parent"]
                if not 0<=parent<len(nodes) or nodes[parent]["status"]!="evaluated":
                    raise ValueError("Parent is not evaluated")
                terms=normalize(response["terms"],width)
                previous=set(tuple(t) for t in nodes[parent]["terms"])
                new=set(terms)
                if len(new-previous)!=1 or len(previous-new)>1 or terms in visited:
                    raise ValueError("Expected new one-edge feature mutation")
            except (ValueError,TypeError,KeyError,IndexError,OSError,TimeoutError) as exc:
                history.append(dict(attempt=step,status="rejected",reason=type(exc).__name__))
                continue
        visited.add(terms)
        node=dict(id=len(nodes),parent=parent,terms=[list(t) for t in terms])
        try:
            pred=_predict(X[:train],y[:train],X[train:cut],terms,alpha)
            node.update(status="evaluated",validation_mae=_mae(pred,y[train:cut]))
        except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
            node.update(status="failed",reason=type(exc).__name__)
        nodes.append(node)
        history.append(dict(attempt=step,node=node["id"],status=node["status"]))
    winner=min((n for n in nodes if n["status"]=="evaluated"),key=score)
    terms=normalize(winner["terms"],width)
    # Freeze selection before accessing calibration or test labels.
    pc=_predict(X[:cut],y[:cut],X[cut:end],terms,alpha)
    radius=float(np.sort(abs(pc-y[cut:end]))[math.ceil((calibration+1)*coverage)-1])
    pred=_predict(X[:cut],y[:cut],X[end:],terms,alpha)
    baseline_pred=np.full(len(pred),float(y[:cut].mean()))
    actual=y[end:]; lo=pred-radius; hi=pred+radius
    if not np.isfinite(np.r_[radius,lo,hi]).all(): raise ValueError("Nonfinite interval")
    return dict(selected=winner["id"],selected_terms=winner["terms"],validation_mae=winner["validation_mae"],
                nodes=nodes,attempts=history,attempt_budget=budget,proposal_source="external" if proposer else "offline_tree",
                policy="external" if proposer else policy, selected_alpha=alpha,
                budget_used=len(history), rejected_proposals=sum(h["status"]=="rejected" for h in history),
                failed_candidates=sum(n["status"]=="failed" for n in nodes),
                evaluated_candidates=sum(n["status"]=="evaluated" for n in nodes)-1,
                split=[train,validation,calibration,len(actual)],test_mae=_mae(pred,actual),
                baseline_mae=_mae(baseline_pred,actual),predictions=pred.tolist(),actual=actual.tolist(),
                baseline_predictions=baseline_pred.tolist(),lower=lo.tolist(),upper=hi.tolist(),
                interval_radius=radius,nominal_coverage=coverage,observed_coverage=float(np.mean((lo<=actual)&(actual<=hi))),
                scope="Bounded compositional regression; chronological residual intervals are descriptive. No open-ended code execution or scientific validity guarantee.")

def main():
    from scripts.data_engine import read_csv
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path); p.add_argument("output",type=Path)
    p.add_argument("--target",required=True); p.add_argument("--features",nargs="+",required=True)
    for name in ("train","validation","calibration"): p.add_argument("--"+name,type=int,required=True)
    p.add_argument("--budget",type=int,default=48); p.add_argument("--agent",action="store_true")
    p.add_argument("--policy",choices=POLICIES,default="balanced_v2")
    a=p.parse_args()
    raw=a.csv.read_bytes()
    X,y=read_csv(a.csv,a.target,a.features)
    if a.csv.read_bytes()!=raw: raise ValueError("Input changed during read")
    client=None
    if a.agent:
        from scripts.runtime import Client
        client=Client("builder")
    result=search(X,y,a.train,a.validation,a.calibration,a.budget,proposer=client,policy=a.policy)
    result.update(input_sha256=hashlib.sha256(raw).hexdigest(),target=a.target,features=a.features)
    with a.output.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)

if __name__=="__main__": main()
