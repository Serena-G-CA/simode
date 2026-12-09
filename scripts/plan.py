"""Source-grounded task proposals and dependency-aware planning."""
import argparse
import json
import re
from pathlib import Path
from scripts.intake import sections, inventory, digest

MARKER = re.compile(r"^\s*(?:(?:question|task|part)\s+([0-9]+|[A-Z])\b[.:)]?\s*|([0-9]+)[.)、]\s+|第([一二三四五六七八九十0-9]+)问[:：]?\s*)", re.I)
ADMIN = re.compile(r"^(?:submit|submission|appendix|references|data files|file format|your pdf|page limit|提交|参考文献|附件|格式)\b", re.I)
METHODS = [
    (r"forecast|predict|预测", "forecast", "Persistence or historical mean", "Chronological or group holdout; inspect leakage"),
    (r"optimi[sz]|maximi[sz]|minimi[sz]|allocat|优化|最大化|最小化|分配", "optimization", "Feasible simple policy", "Constraint residuals and parameter stress tests"),
    (r"rank|prioriti[sz]|评分|排序|评价", "ranking", "Equal-weight ranking", "Weight perturbation and rank stability"),
    (r"associat|correlat|effect|explain|影响|相关|解释", "statistical", "Intercept-only model", "Held-out error and uncertainty; no causal claim without identification"),
    (r"simulat|dynamics|仿真|动力学", "simulation", "Simple mechanistic model", "Conservation checks and convergence under smaller step sizes"),
]

def propose(brief, data):
    blocks = sections(brief)
    attachments = [inventory(p) for p in data]
    tasks, excluded = [], []
    for location, body in blocks:
        for n, line in enumerate(body.splitlines(), 1):
            match = MARKER.match(line)
            if not match:
                continue
            excerpt = line.strip()
            rest = line[match.end():].strip()
            source = dict(location=location, line=n, excerpt=excerpt)
            if ADMIN.match(rest):
                excluded.append(source)
                continue
            candidates = [dict(family=f, baseline=b, validation=v)
                          for pattern, f, b, v in METHODS if re.search(pattern, rest, re.I)]
            tasks.append(dict(id=f"Q{len(tasks)+1}", source=source,
                              candidates=candidates, required_fields=[], assumptions=[],
                              depends_on=[], status="needs_review"))
    return dict(brief_sha256=digest(brief), attachments=attachments, tasks=tasks,
                excluded=excluded, coverage="explicit markers only; manual review required")

def audit(plan):
    """Check structure, field availability and dependencies; never certify a solution."""
    tasks = plan["tasks"]
    ids = [t["id"] for t in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate task IDs")
    index = {t["id"]: t for t in tasks}
    fields = {(a["filename"], sheet, h) for a in plan["attachments"]
              for sheet, table in a.get("tables", {}).items()
              for h in table["headers"] if h and table["headers"].count(h) == 1}
    visiting, done, order = set(), set(), []
    def visit(key):
        if key not in index:
            raise ValueError("Unknown dependency: " + key)
        if key in visiting:
            raise ValueError("Dependency cycle")
        if key in done:
            return
        visiting.add(key)
        for dep in index[key]["depends_on"]:
            visit(dep)
        visiting.remove(key)
        done.add(key)
        order.append(key)
    for key in ids:
        visit(key)
    reports = {}
    for key in order:
        task = index[key]
        missing = [f for f in task["required_fields"]
                   if (f["file"], f["sheet"], f["column"]) not in fields]
        reasons = []
        if missing:
            reasons.append("Missing or ambiguous columns")
        if not task.get("assumptions"):
            reasons.append("Assumptions not recorded")
        if not task.get("selected_method") or not task.get("baseline") or not task.get("validation"):
            reasons.append("Method, baseline and validation must be approved")
        if task.get("data_required", True) and not task["required_fields"]:
            reasons.append("Required fields not specified")
        if any(reports[d]["status"] != "ready_to_execute" for d in task["depends_on"]):
            reasons.append("Dependency not ready")
        status = "blocked" if missing else "needs_review" if reasons else "ready_to_execute"
        reports[key] = dict(status=status, missing=missing, reasons=reasons)
    return dict(order=order, tasks=reports, complete=False,
                note="Readiness is not execution or numerical verification.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("propose")
    p.add_argument("brief", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--data", nargs="*", type=Path, default=[])
    a = sub.add_parser("audit")
    a.add_argument("plan", type=Path)
    args = parser.parse_args()
    if args.command == "propose":
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(propose(args.brief, args.data), out, ensure_ascii=False, indent=2)
    else:
        print(json.dumps(audit(json.loads(args.plan.read_text(encoding="utf-8"))), indent=2))

if __name__ == "__main__":
    main()
