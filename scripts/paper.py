"""Produce a source-linked LaTeX results report from a checked pipeline run."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from scripts.pipeline import audit

def tex(s):
    escapes={"\\":r"\textbackslash{}", "&":r"\&", "%":r"\%", "$":r"\$", "#":r"\#",
             "_":r"\_", "{":r"\{", "}":r"\}", "~":r"\textasciitilde{}", "^":r"\textasciicircum{}"}
    return "".join(escapes.get(c,c) for c in str(s))

def compile_latex(destination, stem):
    """Run one bounded TeX build and return its actual delivery status."""
    engine = shutil.which("pdflatex")
    if not engine:
        return "compiler_unavailable"
    try:
        proc = subprocess.run([engine, "-no-shell-escape", "-interaction=nonstopmode",
                               "-halt-on-error", stem+".tex"], cwd=destination,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        (destination/"compile.log").write_bytes(proc.stdout)
        return "compiled" if proc.returncode == 0 and (destination/(stem+".pdf")).is_file() else "failed"
    except subprocess.TimeoutExpired:
        return "timeout"


def report(run_dir, destination, compile_pdf=False):
    run_dir,destination=Path(run_dir),Path(destination)
    m=audit(run_dir)
    destination.mkdir(parents=True,exist_ok=False)
    lines=[r"\documentclass[11pt]{article}",r"\usepackage[margin=1in]{geometry}",
           r"\usepackage{booktabs,amsmath}",r"\title{Mathematical Modeling: Computational Results}",
           r"\author{}",r"\date{}",r"\begin{document}",r"\maketitle",
           r"\section{Scope}", "This report summarizes executed numerical tasks. It is not a complete contest solution.",
           "Execution status: "+tex(m["status"])+". Scientific assumptions and source fidelity require independent review."]
    for key,meta in m["tasks"].items():
        r=json.loads((run_dir/meta["file"]).read_text())
        lines.extend([r"\section{"+tex(key)+"}","Artifact: "+tex(meta["file"])+r"\par"])
        if r["status"]!="executed":
            lines.append("Blocked; no result claim is made.")
            continue
        v=r["result"]
        if r["kind"]=="regression":
            lines.extend(["Model: "+tex(v["selected"])+r"\par","Split: "+tex(v["mode"])+r"\par",
                          r"\begin{tabular}{lr}\toprule Metric & Value\\\midrule",
                          "Held-out MAE & "+format(v["test"]["mae"],".6g")+r"\\",
                          "Held-out RMSE & "+format(v["test"]["rmse"],".6g")+r"\\",
                          "Baseline MAE & "+format(v["baseline_test"]["mae"],".6g")+r"\\",
                          r"\bottomrule\end{tabular}\par",
                          "Predictor availability and split assumptions require review."])
        elif r["kind"]=="decision":
            lines.extend([r"\begin{tabular}{lrr}\toprule Alternative & Utility & First-place share\\\midrule"])
            for i,(s,p) in enumerate(zip(v["scores"],v["first_place_share"]),1):
                lines.append(f"{i} & {s:.6g} & {p:.6g}"+r"\\")
            lines.extend([r"\bottomrule\end{tabular}\par","Shares describe assumed weight variation, not empirical probabilities."])
        else:
            lines.append("Numerical review passed. Consult the linked machine-readable artifact for the solver-specific result.")
        lines.append("SHA-256: "+tex(meta["sha256"])+r"\par")
    lines.extend([r"\section{Limitations}","No claims of causality, external validity or competition performance are established by execution alone.",
                  r"\end{document}"])
    (destination/"report.tex").write_text("\n".join(lines)+"\n",encoding="utf-8")
    status={"latex_source":"report.tex","pdf_status":"not_requested","run_status":m["status"]}
    if compile_pdf:
        status["pdf_status"]=compile_latex(destination,"report")
    (destination/"delivery.json").write_text(json.dumps(status,indent=2))
    return status

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run",type=Path); p.add_argument("output",type=Path); p.add_argument("--pdf",action="store_true")
    a=p.parse_args()
    result=report(a.run,a.output,a.pdf)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["run_status"]=="executed" and result["pdf_status"] in ("not_requested","compiled") else 1)
