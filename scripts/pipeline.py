"""Execute a frozen, typed multi-task modeling plan and deliver audited artifacts."""
import argparse
import hashlib
import json
import re
import os
import tempfile
from scripts.nonlinear import solve as nonlinear_solve
from scripts.reasoning import check as reasoning_check
from scripts.lunar import analyze as lunar_analyze
from scripts.fan_votes import infer as fan_infer
from benchmarks.fan_share_replay import evaluate as fan_dataset
from scripts.battery import analyze as battery_analyze
from numpy.linalg import LinAlgError
from pathlib import Path
from scripts.data_engine import read_csv, evaluate
from scripts.scenario import analyze
from scripts.router import dispatch
from scripts.model_search import search
from scripts.adaptive import search as adaptive_search
from scripts.experiment import experiment
from scripts.experiment_tree import search as tree_search
from scripts.certificate import certify
from scripts.forecast_search import evaluate as forecast_search
from scripts.forecast import read_series

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)

def atomic_json(path,obj):
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            json.dump(obj,f,indent=2,allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def source_path(plan_path, name):
    root=plan_path.parent.resolve()
    p=(root/name).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Input path escapes plan directory")
    return p

def run(plan_path, output, resume=False):
    plan_path, output = Path(plan_path), Path(output)
    raw = plan_path.read_bytes()
    plan = json.loads(raw)
    tasks = plan["tasks"]
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 50:
        raise ValueError("Expected 1–50 tasks")
    if any(not isinstance(t, dict) or "id" not in t for t in tasks):
        raise ValueError("Each task must be an object with an ID")
    ids = [t["id"] for t in tasks]
    if any(not isinstance(k, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", k) for k in ids) or len(set(ids)) != len(ids):
        raise ValueError("Task IDs must be unique safe identifiers")
    if any(k.lower() in ("plan", "manifest", "checkpoint") for k in ids) or len({k.lower() for k in ids}) != len(ids):
        raise ValueError("Reserved or case-colliding task IDs")
    # Validate the complete dependency graph before creating any artifacts.
    seen = set()
    for task in tasks:
        deps = task.get("depends_on", [])
        if not isinstance(deps, list) or any(not isinstance(d, str) or d not in seen for d in deps):
            raise ValueError("Dependencies must refer to earlier tasks")
        if len(deps) != len(set(deps)):
            raise ValueError("Duplicate dependencies")
        seen.add(task["id"])
    plan_hash=hashlib.sha256(raw).hexdigest()
    inputs={}
    for t in tasks:
        if "csv" in t:
            source=source_path(plan_path,t["csv"])
            inputs[t["id"]]=digest(source) if source.is_file() else None
    checkpoint=output/"checkpoint.json"
    if resume:
        if (output/"manifest.json").exists():
            m=audit(output)
            if m["plan_sha256"]!=plan_hash: raise ValueError("Plan changed")
            if m.get("input_hashes")!=inputs: raise ValueError("Inputs changed")
            return m
        state=json.loads(checkpoint.read_text(encoding="utf-8"))
        if state["plan_sha256"]!=plan_hash or digest(output/"plan.json")!=plan_hash:
            raise ValueError("Plan changed")
        if state["input_hashes"]!=inputs: raise ValueError("Inputs changed")
        records=state["tasks"]
        if set(records)!=set(ids[:len(records)]): raise ValueError("Invalid checkpoint prefix")
        for t in tasks[:len(records)]:
            meta=records[t["id"]]
            path=output/(t["id"]+".json")
            if path.is_symlink() or meta["file"]!=path.name or digest(path)!=meta["sha256"]:
                raise ValueError("Checkpoint artifact checksum mismatch")
            record=json.loads(path.read_text())
            if record["status"]!=meta["status"] or record["status"] not in ("executed","blocked"):
                raise ValueError("Checkpoint status mismatch")
            if record["status"]=="executed":
                if record.get("kind")!=t.get("kind") or not isinstance(record.get("result"),dict) or any(records[d]["status"]!="executed" for d in t.get("depends_on",[])):
                    raise ValueError("Invalid checkpoint result")
    else:
        output.mkdir(parents=True, exist_ok=False)
        (output/"plan.json").write_bytes(raw)
        records={}
        atomic_json(checkpoint,dict(plan_sha256=plan_hash,input_hashes=inputs,tasks=records))
    for t in tasks:
        key = t["id"]
        if key in records: continue
        deps = t.get("depends_on", [])
        if not isinstance(deps, list) or any(d not in records for d in deps):
            raise ValueError("Dependencies must refer to earlier tasks")
        if any(records[d]["status"] != "executed" for d in deps):
            record = {"status":"blocked", "reason":"Dependency not executed"}
        else:
            try:
                kind = t["kind"]
                if kind == "regression":
                    source = source_path(plan_path,t["csv"])
                    before = digest(source)
                    if before!=inputs[key]: raise ValueError("Input changed since preflight")
                    X,y = read_csv(source,t["target"],t["features"])
                    if digest(source) != before:
                        raise ValueError("Input changed during read")
                    result = evaluate(X,y,t.get("mode","chronological"),t.get("seed",42))
                    result.update(input_sha256=before,features=t["features"],target=t["target"])
                elif kind == "model_search":
                    source = source_path(plan_path,t["csv"])
                    before = digest(source)
                    if before!=inputs[key]: raise ValueError("Input changed since preflight")
                    X,y = read_csv(source,t["target"],t["features"])
                    if digest(source) != before:
                        raise ValueError("Input changed during read")
                    result = search(X,y,t["train"],t["validation"],t.get("seed",42))
                    result.update(input_sha256=before,target=t["target"],features=t["features"])
                elif kind == "adaptive_search":
                    source=source_path(plan_path,t["csv"])
                    before=digest(source)
                    if before!=inputs[key]: raise ValueError("Input changed since preflight")
                    X,y=read_csv(source,t["target"],t["features"])
                    if digest(source)!=before:
                        raise ValueError("Input changed during read")
                    result=adaptive_search(X,y,t["train"],t["validation"],t["calibration"],t.get("mode","chronological"),t.get("seed",42),t.get("coverage",.9))
                    result.update(input_sha256=before,target=t["target"],features=t["features"])
                elif kind in ("experiment", "experiment_tree"):
                    source=source_path(plan_path,t["csv"])
                    before=digest(source)
                    if before!=inputs[key]: raise ValueError("Input changed since preflight")
                    X,y=read_csv(source,t["target"],t["features"])
                    if digest(source)!=before: raise ValueError("Input changed during read")
                    runner=tree_search if kind=="experiment_tree" else experiment
                    result=runner(X,y,t["train"],t["validation"],t["calibration"],t.get("budget",48 if kind=="experiment_tree" else 8),t.get("coverage",.9))
                    result.update(input_sha256=before,target=t["target"],features=t["features"])
                elif kind == "forecast_search":
                    source=source_path(plan_path,t["csv"])
                    raw_series=source.read_bytes()
                    if hashlib.sha256(raw_series).hexdigest()!=inputs[key]: raise ValueError("Input changed since preflight")
                    _,values=read_series(raw_series,t["time"],t["target"])
                    result=forecast_search(values,t["train"],t["validation"],t.get("horizons",[1,3,6]),t.get("lags",[2,4,8]))
                    result.update(input_sha256=hashlib.sha256(raw_series).hexdigest())
                elif kind == "lp_certificate":
                    result = certify(t["spec"])
                    if not result["certified"]:
                        raise ValueError("LP optimality certificate failed")
                elif kind == "nonlinear":
                    result=nonlinear_solve(t["spec"])
                elif kind == "reasoning":
                    result=reasoning_check(t["spec"])
                elif kind == "lunar":
                    result=lunar_analyze(**t["spec"])
                elif kind == "fan_dataset":
                    raw_data=source_path(plan_path,t["csv"]).read_bytes()
                    if hashlib.sha256(raw_data).hexdigest()!=inputs[key]:
                        raise ValueError("Input changed since preflight")
                    result=fan_dataset(raw_data)
                elif kind == "fan_votes":
                    result=fan_infer(**t["spec"])
                elif kind == "battery":
                    result=battery_analyze(**t["spec"])
                elif kind == "decision":
                    result = analyze(**t["spec"])
                elif kind == "solver":
                    result = dispatch(t["proposal"])
                    if not result["review"]["passed"]:
                        raise ValueError("Numerical review failed")
                else:
                    raise ValueError("Unsupported task kind")
                # Reject nonfinite or nonserializable results before marking success.
                json.dumps(result,allow_nan=False)
                record = {"status":"executed","kind":kind,"result":result}
            except (ValueError, TypeError, KeyError, OSError, ArithmeticError, LinAlgError, IndexError) as e:
                record = {"status":"blocked","reason":str(e)}
        path = output/(key+".json")
        atomic_json(path,record)
        records[key] = dict(status=record["status"], file=path.name, sha256=digest(path))
        atomic_json(checkpoint,dict(plan_sha256=plan_hash,input_hashes=inputs,tasks=records))
    manifest = dict(plan_sha256=plan_hash,input_hashes=inputs,tasks=records,
                    status="executed" if all(r["status"]=="executed" for r in records.values()) else "blocked",
                    scope="Execution status only; scientific assumptions and source fidelity require review.")
    atomic_json(output/"manifest.json",manifest)
    return manifest

def audit(output):
    output = Path(output)
    m = json.loads((output/"manifest.json").read_text())
    if digest(output/"plan.json") != m["plan_sha256"]:
        raise ValueError("Plan checksum mismatch")
    plan = json.loads((output/"plan.json").read_text())
    if set(m["tasks"]) != {t["id"] for t in plan["tasks"]}:
        raise ValueError("Task inventory mismatch")
    for task in plan["tasks"]:
        key = task["id"]
        meta = m["tasks"][key]
        if meta["status"] not in ("executed", "blocked"):
            raise ValueError("Unknown task status")
        if meta["status"] == "executed" and any(m["tasks"][d]["status"] != "executed" for d in task.get("depends_on", [])):
            raise ValueError("Executed task has blocked dependency")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",key) or meta["file"] != key+".json":
            raise ValueError("Invalid artifact path")
        p=output/meta["file"]
        if digest(p)!=meta["sha256"]:
            raise ValueError("Task checksum mismatch: "+key)
        record = json.loads(p.read_text())
        if record["status"] != meta["status"]:
            raise ValueError("Task status mismatch")
        if meta["status"] == "executed" and (record.get("kind") != task.get("kind") or not isinstance(record.get("result"), dict)):
            raise ValueError("Task result does not match plan")
    expected="executed" if all(t["status"]=="executed" for t in m["tasks"].values()) else "blocked"
    if m["status"] != expected:
        raise ValueError("Manifest status mismatch")
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    r=sub.add_parser("run"); r.add_argument("plan",type=Path); r.add_argument("output",type=Path); r.add_argument("--resume",action="store_true")
    a=sub.add_parser("audit"); a.add_argument("output",type=Path)
    args=p.parse_args()
    result=run(args.plan,args.output,resume=args.resume) if args.command=="run" else audit(args.output)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="executed" else 1

if __name__=="__main__":
    raise SystemExit(main())
