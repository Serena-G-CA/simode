"""Register full contest briefs and replay the planning stage without claiming solutions."""
import argparse
import json
from pathlib import Path
from scripts.plan import propose, audit

def prepare_suite(manifest, root):
    cases=[]
    for case in manifest["cases"]:
        brief=root/case["brief"]
        data=[root/p for p in case.get("data",[])]
        if not brief.is_file() or any(not p.is_file() for p in data):
            cases.append({"id":case["id"],"status":"missing_inputs"})
            continue
        plan=propose(brief,data)
        cases.append({"id":case["id"],"status":"planning_only","plan":plan,"audit":audit(plan)})
    return {"cases":cases,"scope":"Full-brief intake only; no contest solution score"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path); p.add_argument("root",type=Path)
    a=p.parse_args()
    print(json.dumps(prepare_suite(json.loads(a.manifest.read_text()),a.root),ensure_ascii=False,indent=2))
