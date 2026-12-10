"""Compile an evidence-linked contest manuscript draft; unresolved questions stay visible."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from scripts.pipeline import audit
from scripts.paper import tex
from scripts.figures import prediction_figure

def build(run, outline, output, compile_pdf=False):
    run,output=Path(run),Path(output)
    manifest=audit(run)
    sections=("problem","assumptions","notation","derivation","limitations","references")
    for s in sections:
        if not isinstance(outline.get(s),str) or not outline[s].strip(): raise ValueError("Missing section: "+s)
    questions=outline.get("questions")
    if not isinstance(questions,dict) or not questions: raise ValueError("Provide question-to-task mapping")
    lines=[r"\documentclass[11pt]{article}",r"\usepackage[margin=1in]{geometry}",r"\usepackage{amsmath,booktabs,graphicx}",r"\begin{document}",r"\section*{Summary Sheet}",tex(outline["problem"])]
    blocked=[]
    figures=[]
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
            if all(k in v for k in ("actual","predictions","baseline_predictions")):
                filename="figure-"+key+".pdf"
                figures.append((v,filename))
                lines.extend([r"\begin{center}",r"\includegraphics[width=.9\linewidth]{"+filename+"}",r"\end{center}"])
            for horizon, metrics in v.get("horizons",{}).items():
                lines.append(tex("Horizon "+horizon+": MAE "+format(metrics["test_mae"],".6g")+", baseline "+format(metrics["baseline_mae"],".6g"))+r"\par")
            if "identification_bounds" in v and "fan_share" in v:
                lines.extend([r"\begin{center}\begin{tabular}{rrrr}\toprule",
                              r"Index & Representative & Lower & Upper \\ \midrule"])
                for i,(p,(lo,hi)) in enumerate(zip(v["fan_share"],v["identification_bounds"])):
                    lines.append(f"{i+1} & {p:.4f} & {lo:.4f} & {hi:.4f} "+r"\\")
                lines.extend([r"\bottomrule\end{tabular}\end{center}",
                              "Identification bounds are not statistical confidence intervals."])
            if "nominal" in v and "disrupted" in v:
                for scenario in ("nominal","disrupted"):
                    lines.extend([tex(scenario.title())+r"\par",r"\begin{center}\begin{tabular}{lrrr}\toprule",
                                  r"Mode & Years & Cost & Emissions \\ \midrule"])
                    for mode,row in v[scenario].items():
                        if row["status"]=="feasible":
                            lines.append(tex(mode)+f" & {row['years']:.3g} & {row['cost']:.3g} & {row['emissions']:.3g} "+r"\\")
                        else: lines.append(tex(mode)+r" & Infeasible & -- & -- \\")
                    lines.append(r"\bottomrule\end{tabular}\end{center}")
            for name in ("variables","max_violation","verdict","checked_points","witness","difference","fan_share","percentage_bottom","rank_bottom","feasible_weeks","mean_identification_width","different_bottom_sets","full_season_inventory","selected","selected_terms","selected_alpha","policy","parameter","attempt_budget","budget_used","rejected_proposals","failed_candidates","evaluated_candidates","proposal_source","test","baseline_test","scores","first_place_share","test_mae","baseline_mae","paired_delta_interval","nominal_coverage","observed_coverage","interval_radius","scope","time_to_empty_hours","remaining_soc","energy_used_wh","sensitivity","objective","duality_gap","certified","result","review"):
                if name in v: lines.append(tex(name+": "+json.dumps(v[name],ensure_ascii=True)[:1200])+r"\par")
        else: lines.append("UNRESOLVED: "+tex(record.get("reason","Blocked")))
        lines.append("SHA-256: "+tex(meta["sha256"])+r"\par")
    lines.extend([r"\section{Reproducibility}", "Run the archived plan and audit its manifest. Human verification of derivations, citations and contest rules is required.",r"\end{document}"])
    output.mkdir(parents=True,exist_ok=False)
    for values,filename in figures:
        prediction_figure(values,output/filename)
    (output/"manuscript.tex").write_text("\n".join(lines),encoding="utf-8")
    status=dict(status="draft" if not blocked and manifest["status"]=="executed" else "incomplete",unresolved=blocked,compiled=False)
    if compile_pdf:
        engine=shutil.which("pdflatex")
        status["pdf_status"]="compiler_unavailable"
        if engine:
            try:
                proc=subprocess.run([engine,"-no-shell-escape","-interaction=nonstopmode","-halt-on-error","manuscript.tex"],cwd=output,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
                (output/"compile.log").write_bytes(proc.stdout)
                status["compiled"]=proc.returncode==0 and (output/"manuscript.pdf").is_file()
                status["pdf_status"]="compiled" if status["compiled"] else "failed"
            except subprocess.TimeoutExpired:
                status["pdf_status"]="timeout"
    (output/"delivery.json").write_text(json.dumps(status,indent=2))
    return status

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run",type=Path); p.add_argument("outline",type=Path); p.add_argument("output",type=Path)
    p.add_argument("--pdf",action="store_true")
    a=p.parse_args()
    result=build(a.run,json.loads(a.outline.read_text()),a.output,a.pdf)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["status"]=="draft" and (not a.pdf or result["compiled"]) else 1)
