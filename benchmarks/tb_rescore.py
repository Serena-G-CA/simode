"""Verifier-side adapter to a pinned upstream TB-MathModel local scorer."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

UPSTREAM="f4ea69de420aff2a9b5cff92c5d76f953b171650"

def summarize(result):
    report={k:result[k] for k in ("raw_panel_score","scoreable_count","effective_metric_count")}
    report.update(b_eval=result["b_eval"]["reward"],bo_eval=result["bo_eval"]["reward"])
    if not all(type(v) in (int,float) and math.isfinite(v) for v in report.values()):
        raise ValueError("Nonfinite scorer output")
    if report["effective_metric_count"]<1 or report["scoreable_count"]!=report["effective_metric_count"]:
        raise ValueError("Missing scored fields")
    return report

def score(module,config,root):
    out={}
    for name in ("baseline","selected"):
        raw=(root/(name+".json")).read_bytes()
        data=json.loads(raw)
        out[name]=summarize(module.score_artifact(data,config,"B-Eval"))
        out[name]["submission_sha256"]=hashlib.sha256(raw).hexdigest()
    out["delta"]={k:out["selected"][k]-out["baseline"][k] for k in ("raw_panel_score","b_eval","bo_eval")}
    return out

def feedback(diagnostics, report):
    """Compare two distinct evaluation targets without using either to retune."""
    h=diagnostics["holdout"]
    gain=h["baseline"]["mean_total_variation"]-h["selected"]["mean_total_variation"]
    external=report["delta"]["raw_panel_score"]
    if not all(math.isfinite(v) for v in (gain,external)):
        raise ValueError("Nonfinite comparison")
    sign=lambda v: 1 if v>1e-12 else -1 if v< -1e-12 else 0
    a,b=sign(gain),sign(external)
    status=("both_improve" if a==b==1 else "both_degrade" if a==b==-1 else
            "evaluation_disagreement" if a*b==-1 else "mixed_or_tied")
    return {"status":status,"holdout_tv_gain":gain,"external_panel_gain":external,
            "interpretation":"Different evaluation targets: observed held-out distributions versus a public paper-derived final numeric field.",
            "action":"Archive the disagreement; preregister target-aligned metrics and evaluate on a new untouched task. Do not retune against the revealed reference."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("scorer","config","submissions","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    # Execute only the explicitly supplied trusted, pinned upstream scorer, in verifier job.
    spec=importlib.util.spec_from_file_location("tb_local_scoring",a.scorer)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report=score(module,json.loads(a.config.read_text()),a.submissions)
    report["feedback"]=feedback(json.loads((a.submissions/"diagnostics.json").read_text()),report)
    report.update(upstream_commit=UPSTREAM,scorer_sha256=hashlib.sha256(a.scorer.read_bytes()).hexdigest(),
                  config_sha256=hashlib.sha256(a.config.read_bytes()).hexdigest(),
                  scope="Upstream local numerical rescoring only; not Harbor full verifier, Multi-O leaderboard, or complete contest evaluation.",
                  exposure="Public task; candidate job received only the original data file, not reference answers or scoring config.")
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
