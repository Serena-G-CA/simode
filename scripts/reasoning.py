"""Exact rational polynomial identity checks and bounded counterexample search."""
from fractions import Fraction
from itertools import product
import math

def canonical(terms,names):
    if not isinstance(terms,list) or len(terms)>100: raise ValueError("Invalid terms")
    result={}
    for t in terms:
        raw=str(t["coefficient"])
        if len(raw)>80: raise ValueError("Coefficient too long")
        c=Fraction(raw)
        powers=t.get("powers",{})
        if set(powers)-set(names) or any(type(p)!=int or not 0<=p<=8 for p in powers.values()):
            raise ValueError("Invalid powers")
        key=tuple(powers.get(n,0) for n in names)
        if sum(key)>8: raise ValueError("Degree exceeds eight")
        result[key]=result.get(key,Fraction(0))+c
    return {k:v for k,v in result.items() if v}

def check(spec):
    names=spec["variables"]
    if not isinstance(names,list) or not 1<=len(names)<=6 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid variables")
    a=canonical(spec["left"],names); b=canonical(spec["right"],names)
    relation=spec.get("relation","=")
    if relation not in ("=","<=",">="): raise ValueError("Unsupported relation")
    d={k:a.get(k,0)-b.get(k,0) for k in a.keys()|b.keys()}
    d={k:v for k,v in d.items() if v}
    if not d:
        return dict(verdict="proved_identity",checked_points=0,scope="Exact polynomial coefficient equality")
    domain=spec["grid"]
    axes=[]
    for n in names:
        vals=domain[n]
        if not isinstance(vals,list) or not 1<=len(vals)<=25 or any(len(str(v))>80 for v in vals):
            raise ValueError("Invalid rational grid")
        axes.append([Fraction(str(v)) for v in vals])
    if math.prod(map(len,axes))>50000: raise ValueError("Grid exceeds budget")
    for i,x in enumerate(product(*axes),1):
        delta=sum(c*math.prod(v**p for v,p in zip(x,k)) for k,c in d.items())
        if (relation=="=" and delta!=0) or (relation=="<=" and delta>0) or (relation==">=" and delta<0):
            return dict(verdict="counterexample",checked_points=i,witness=dict(zip(names,map(str,x))),difference=str(delta),scope="Exact rational witness")
    return dict(verdict="inconclusive",checked_points=i,scope="Finite grid is not a proof of an inequality or identity")
