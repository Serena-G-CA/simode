"""Compile an evidence-linked contest manuscript draft; unresolved questions stay visible."""
import json
from pathlib import Path
from scripts.pipeline import audit
from scripts.paper import tex

def build(run, outline, output):
    run,output=Path(run),Path(output)
    manifest=audit(run)
    sections=("problem","assumptions","notation","derivation","limitations","references")
    for s in sections:
        if not isinstance(outline.get(s),str) or not outline[s].strip(): raise ValueError("Missing section: "+s)
    questions=outline.get("questions")
    if not isinstance(questions,dict) or not questions: raise ValueError("Provide question-to-task mapping")
    lines=[r"\documentclass[11pt]{article}",r"\usepackage[margin=1in]{geometry}",r"\usepackage{amsmath,booktabs}",r"\begin{document}",r"\section*{Summary Sheet}",tex(outline["problem"])]
    blocked=[]
    for q,ids in questions.items():
        if not isinstance(ids,list) or not ids or any(i not in manifest["tasks"] for i in ids): raise ValueError("Invalid task mapping")
        ok=all(manifest["tasks"][i]["status"]=="executed" for i in ids)
        if not ok: blocked.append(q)
        lines.append(tex(q+": "+("Computational evidence available; interpretation requires review." if ok else "UNRESOLVED"))+r"\par")
    for s in sections:
        lines.extend([r"\section{"+s.title()+"}",tex(outline[s])])
    lines.append(r"\section{Computational Evidence}")
    for key,meta in manifest["tasks"].items():
        record=json.loads((run/meta["file"]).read_text())
        lines.append(r"\subsection{"+tex(key)+"}")
        if record["status"]=="executed":
            v=record["result"]
            for name in ("selected","test","baseline_test","scores","first_place_share","result","review"):
                if name in v: lines.append(tex(name+": "+json.dumps(v[name],ensure_ascii=True)[:1200])+r"\par")
        else: lines.append("UNRESOLVED: "+tex(record.get("reason","Blocked")))
        lines.append("SHA-256: "+tex(meta["sha256"])+r"\par")
    lines.extend([r"\section{Reproducibility}", "Run the archived plan and audit its manifest. Human verification of derivations, citations and contest rules is required.",r"\end{document}"])
    output.mkdir(parents=True,exist_ok=False)
    (output/"manuscript.tex").write_text("\n".join(lines),encoding="utf-8")
    status=dict(status="draft" if not blocked and manifest["status"]=="executed" else "incomplete",unresolved=blocked,compiled=False)
    (output/"delivery.json").write_text(json.dumps(status,indent=2))
    return status
