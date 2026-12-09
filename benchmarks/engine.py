"""Deterministic benchmark for the trusted LP compiler and numerical reviewer."""
import json
from pathlib import Path
from scripts.engine import run, review

def evaluate(cases):
    results=[]
    for case in cases:
        record=run(case["spec"])
        actual=record["result"].get("objective")
        expected=case["expected"]
        passed=(record["status"]=="blocked" if expected is None else
                record["review"]["passed"] and abs(actual-expected)<1e-7)
        results.append(dict(id=case["id"],passed=passed,expected=expected,actual=actual))
    return dict(scope="Synthetic LP fixtures; not contest performance",cases=results,
                passed=sum(r["passed"] for r in results),total=len(results))

if __name__=="__main__":
    cases=json.loads((Path(__file__).parent/"fixtures"/"lp.json").read_text())
    report=evaluate(cases)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report["passed"]==report["total"] else 1)
