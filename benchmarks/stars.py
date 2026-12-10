"""2026 MCM C: judge-score-only elimination baseline (not fan-vote recovery)."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import defaultdict
from pathlib import Path

def evaluate(raw, held_out=(30,31,32,33,34)):
    held_out=tuple(held_out)
    if not held_out or len(set(held_out))!=len(held_out) or any(type(s)!=int or s<1 for s in held_out):
        raise ValueError("Expected unique positive held-out season numbers")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields=reader.fieldnames or []
    if len(set(fields))!=len(fields) or not {"season","celebrity_name","results"}.issubset(fields):
        raise ValueError("Unexpected official CSV schema")
    columns=defaultdict(list)
    for field in fields:
        m=re.fullmatch(r"week(\d+)_judge\d+_score",field)
        if m: columns[int(m[1])].append(field)
    if not columns: raise ValueError("No weekly judge scores")
    groups=defaultdict(list)
    seen=set(); seasons=set()
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("Malformed CSV row")
        season=int(row["season"]); name=row["celebrity_name"].strip(); key=(season,name)
        if season<1 or key in seen or not name: raise ValueError("Duplicate or empty contestant")
        seen.add(key); seasons.add(season)
        eliminated=re.fullmatch(r"Eliminated Week (\d+)",row["results"].strip())
        for week,cols in sorted(columns.items()):
            scores=[]
            for c in cols:
                value=row[c].strip()
                if value.upper() in ("","N/A","NA"): continue
                x=float(value)
                if not math.isfinite(x) or x<0: raise ValueError("Invalid score")
                if x>0: scores.append(x)
            if scores:
                groups[(season,week)].append((name,sum(scores)/len(scores),bool(eliminated and int(eliminated[1])==week)))
    if not held_out or not set(held_out)<seasons: raise ValueError("Require held-out and development seasons")
    results=[]
    skipped=0
    for (season,week),entries in sorted(groups.items()):
        if season not in held_out: continue
        eliminated=[n for n,s,e in entries if e]
        if len(eliminated)!=1 or len(entries)<2:
            skipped+=1
            continue
        low=min(s for n,s,e in entries)
        predicted=[n for n,s,e in entries if s==low]
        results.append(dict(season=season,week=week,contestants=len(entries),tie_size=len(predicted),
            hit=float(eliminated[0] in predicted)/len(predicted),random_baseline=1/len(entries)))
    if not results: raise ValueError("No eligible single-elimination weeks")
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),held_out=list(held_out),eligible_weeks=len(results),skipped_weeks=skipped,
        expected_top1_accuracy=sum(r["hit"] for r in results)/len(results),
        uniform_baseline=sum(r["random_baseline"] for r in results)/len(results),weeks=results,
        scope="Retrospective judge-only baseline, uniform tie breaking; excludes weeks without exactly one recorded elimination. Does not estimate actual fan votes.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path); p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=evaluate(a.csv.read_bytes())
    with a.output.open("x",encoding="utf-8") as out: json.dump(result,out,indent=2,allow_nan=False)
