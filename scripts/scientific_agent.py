"""Generated scientific code with host-scored, sealed scenario evaluation."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import binom
from scripts.battery import simulate
from scripts.code_agent import search_code, write, digest
from scripts.sandbox import DockerRunner, ExecutionError

SOURCE="https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/"
CONTRACTS={
    "ode": "Return a list of SOC values, one per query time in hours. Each scenario has capacity_wh, initial_soc, health, efficiency, segments (hours,power_w), and times. Zero SOC is absorbing.",
    "optimization": "Return [elevator_tonnes, rocket_tonnes]. Inputs give mass, deadline, per-year capacities and per-tonne costs; minimize total cost while delivering exactly mass within deadline.",
    "simulation": "Return a probability estimate of at least required successes in independent Bernoulli trials. Inputs include n, p, required, seed and samples; use the provided simulation budget.",
    "statistics": "Return one probability vector per query roster, aligned to feature rows. Fit using train events (x, y, with y the zero-based eliminated row). Query events contain only x. Use conditional single-elimination probabilities."
}

def numeric(value, shape):
    try:
        a=np.asarray(value,float)
    except (TypeError,ValueError,OverflowError) as exc:
        raise ExecutionError("invalid_numeric_output") from exc
    if a.shape!=shape or not np.isfinite(a).all():
        raise ExecutionError("invalid_numeric_output")
    return a

def score(kind, problem, expected, value):
    if kind=="ode":
        a=numeric(value,(len(expected),))
        if np.any(a<0) or np.any(a>1) or np.any(np.diff(a)>1e-8):
            raise ExecutionError("soc_physical_violation")
        return float(np.mean(abs(a-expected)))
    if kind=="optimization":
        a=numeric(value,(2,))
        caps=np.asarray(problem["capacities"])*problem["deadline"]
        mass=problem["mass"]
        tol=1e-7*max(1,mass)
        if np.any(a< -tol) or np.any(a>caps+tol) or abs(a.sum()-mass)>tol:
            raise ExecutionError("allocation_infeasible")
        cost=float(a@problem["costs"])
        if cost<expected-1e-6*max(1,abs(expected)):
            raise ExecutionError("objective_below_reference")
        return max(0.,cost-expected)/max(1.,abs(expected))
    if kind=="simulation":
        a=float(numeric(value,()))
        if not 0<=a<=1:
            raise ExecutionError("probability_out_of_range")
        return abs(a-expected)
    if kind=="statistics":
        if not isinstance(value,list) or len(value)!=len(expected):
            raise ExecutionError("invalid_roster_count")
        losses=[]
        for p,event,y in zip(value,problem["query"],expected):
            a=numeric(p,(len(event["x"]),))
            if np.any(a<0) or not np.isclose(a.sum(),1,atol=1e-8,rtol=0):
                raise ExecutionError("invalid_probabilities")
            losses.append(-math.log(max(float(a[y]),1e-15)))
        return float(np.mean(losses))
    raise ValueError("Unknown task")

def battery_case(capacity, loads, initial=1., health=.9, efficiency=.95):
    times=[0.]
    for row in loads:
        times.append(times[-1]+row["hours"])
    problem=dict(capacity_wh=capacity,initial_soc=initial,health=health,efficiency=efficiency,segments=loads,times=times)
    actual=[initial]+[simulate(capacity,loads[:i],initial,health,efficiency)["remaining_soc"] for i in range(1,len(times))]
    return problem,actual

def allocation_case(mass, deadline, capacities, costs):
    problem=dict(mass=mass,deadline=deadline,capacities=capacities,costs=costs)
    lo=max(0,mass-capacities[1]*deadline); hi=min(mass,capacities[0]*deadline)
    if lo>hi: raise ValueError("Infeasible reference scenario")
    e=hi if costs[0]<costs[1] else lo
    return problem,e*costs[0]+(mass-e)*costs[1]

def simulation_case(n,p,required,seed):
    return dict(n=n,p=p,required=required,seed=seed,samples=20000),float(binom.sf(required-1,n,p))

def contest_cases(kind):
    # Parameters are illustrative stress scenarios, not measured contest data.
    if kind=="ode":
        def loads(p): return [dict(hours=2,power_w=x) for x in p]
        return ([battery_case(15,loads([1,3,2])),battery_case(12,loads([3,4,2]))],
                [battery_case(17,loads([.5,2,4]),.8),battery_case(9,loads([4,4,1]))])
    if kind=="optimization":
        return ([allocation_case(100,4,[20,15],[1,3]),allocation_case(60,3,[10,20],[4,2])],
                [allocation_case(120,5,[15,20],[2,5]),allocation_case(70,4,[12,12],[5,1])])
    if kind=="simulation":
        return ([simulation_case(20,.8,15,41),simulation_case(30,.6,18,42)],
                [simulation_case(40,.7,30,71),simulation_case(12,.9,11,72)])
    raise ValueError("Statistics requires official or explicit fixture data")

def statistics_cases(raw, train_end=24, validation_end=29, require_full=True):
    from benchmarks.stars_predict import parse
    events,seasons,_=parse(raw)
    if require_full and seasons!=set(range(1,35)):
        raise ValueError("Official replay requires all 34 seasons")
    train=[e for e in events if e[0]<=train_end]
    val=[e for e in events if train_end<e[0]<=validation_end]
    test=[e for e in events if e[0]>validation_end]
    if not all((train,val,test)): raise ValueError("Empty split")
    def scenario(fit,query):
        return (dict(train=[dict(x=e[3].tolist(),y=e[4]) for e in fit],
                     query=[dict(x=e[3].tolist()) for e in query]),[e[4] for e in query])
    return [scenario(train,val)],[scenario(train+val,test)]

def run(kind,validation,test,budget,proposer,runner,output):
    if kind not in CONTRACTS or not validation or not test:
        raise ValueError("Unknown domain or empty split")
    if type(budget) is not int or not 1<=budget<=12: raise ValueError("Invalid attempt budget")
    output=Path(output); output.mkdir(parents=True,exist_ok=False)
    def canonical(cases): return json.dumps(cases,sort_keys=True,allow_nan=False).encode()
    write(output/"protocol.json",dict(kind=kind,budget=budget,validation_cases=len(validation),
          test_cases=len(test),validation_sha256=digest(canonical(validation)),test_sha256=digest(canonical(test)),
          image_id=getattr(runner,"image_id",None),source=SOURCE))
    def evaluate(source,cases):
        return float(np.mean([score(kind,p,y,runner.solve(source,p)) for p,y in cases]))
    instruction=("Return JSON code and rationale. Define solve(problem), returning JSON-compatible results. "
                 "No network, files, subprocesses or extra output. Use only installed libraries. "
                 "Revise code or mathematical method using validation feedback. "+CONTRACTS[kind])
    return search_code(instruction,dict(domain=kind,contract=CONTRACTS[kind]),budget,proposer,
        lambda code:evaluate(code,validation),lambda code:dict(test_loss=evaluate(code,test)),output,
        "validation_loss","Host-scored component evaluation, not a full contest submission or award prediction.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=CONTRACTS); p.add_argument("output",type=Path)
    p.add_argument("--image",required=True); p.add_argument("--csv",type=Path)
    p.add_argument("--budget",type=int,default=4); p.add_argument("--allow-external-model",action="store_true")
    a=p.parse_args()
    if not a.allow_external_model: p.error("Explicit external-model consent required")
    if (a.kind=="statistics")!=bool(a.csv): p.error("Statistics requires --csv; other domains do not")
    from scripts.runtime import Client
    raw=a.csv.read_bytes() if a.csv else None
    validation,test=statistics_cases(raw) if raw is not None else contest_cases(a.kind)
    result=run(a.kind,validation,test,a.budget,Client("builder"),DockerRunner(a.image),a.output)
    if raw is not None: write(a.output/"input.json",dict(sha256=digest(raw)))
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["status"]=="evaluated" else 1

if __name__=="__main__": raise SystemExit(main())
