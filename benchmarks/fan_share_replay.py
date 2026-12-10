"""Replay percentage-rule weeks from the original 2026 C CSV.

Conditional consistency is not predictive accuracy: elimination labels constrain the LP.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from scripts.fan_votes import infer

def evaluate(raw):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields=reader.fieldnames or []
    if len(set(fields))!=len(fields) or not {"season","celebrity_name","results"}.issubset(fields):
        raise ValueError("Unexpected CSV schema")
    columns=defaultdict(list)
    for field in fields:
        match=re.fullmatch(r"week(\d+)_judge\d+_score",field)
        if match: columns[int(match[1])].append(field)
    if not columns: raise ValueError("No weekly scores")
    groups=defaultdict(list); seen=set(); seasons=set()
    for row in reader:
        if None in row or any(v is None for v in row.values()): raise ValueError("Malformed row")
        season=int(row["season"]); name=row["celebrity_name"].strip()
        if not 1<=season<=34 or not name or (season,name) in seen: raise ValueError("Invalid contestant")
        seen.add((season,name)); seasons.add(season)
        if not 3<=season<=27: continue
        elimination=re.fullmatch(r"Eliminated Week (\d+)",row["results"].strip())
        for week,cols in sorted(columns.items()):
            scores=[]
            for col in cols:
                raw_score=row[col].strip()
                if raw_score.upper() in ("","N/A","NA"): continue
                score=float(raw_score)
                if not math.isfinite(score) or score<0: raise ValueError("Invalid score")
                if score>0: scores.append(score)
            if scores:
                groups[(season,week)].append((name,sum(scores),bool(elimination and int(elimination[1])==week)))
    eligible=[]; skipped=[]; infeasible=[]
    for (season,week),entries in sorted(groups.items()):
        eliminated=[i for i,e in enumerate(entries) if e[2]]
        key=dict(season=season,week=week)
        if len(eliminated)!=1 or len(entries)<2:
            skipped.append(dict(**key,reason="Not a single recorded elimination"))
            continue
        try:
            r=infer([e[1] for e in entries],eliminated[0])
        except ValueError as exc:
            infeasible.append(dict(**key,reason=str(exc)))
            continue
        names=[e[0] for e in entries]
        eligible.append(dict(**key,contestants=names,eliminated=names[eliminated[0]],fan_share=r["fan_share"],
            identification_bounds=r["identification_bounds"],percentage_bottom=[names[i] for i in r["percentage_bottom"]],
            rank_bottom=[names[i] for i in r["rank_bottom"]]))
    if not eligible: raise ValueError("No eligible feasible percentage-rule weeks")
    widths=[hi-lo for w in eligible for lo,hi in w["identification_bounds"]]
    differing=sum(set(w["percentage_bottom"])!=set(w["rank_bottom"]) for w in eligible)
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),seasons_present=sorted(seasons),
                full_season_inventory=seasons==set(range(1,35)),feasible_weeks=len(eligible),
                skipped_weeks=skipped,infeasible_weeks=infeasible,mean_identification_width=sum(widths)/len(widths),
                different_bottom_sets=differing,weeks=eligible,
                scope="Retrospective percentage-rule weeks in seasons 3–27 (rule-change assumption). Conditional feasibility, not prediction. No observed votes, no judges-save model, no population-wide causal or fairness claim.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path); p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=evaluate(a.csv.read_bytes())
    with a.output.open("x",encoding="utf-8") as f: json.dump(r,f,indent=2,allow_nan=False)
if __name__=="__main__": main()
