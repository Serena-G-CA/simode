"""Local read-only run inspector and model search workspace (Streamlit)."""
import hashlib
import io
import csv
import json
import streamlit as st
from scripts.model_search import search

st.set_page_config(page_title="SIMODE Studio",layout="wide")
st.title("SIMODE Studio")
st.caption("Local modeling workspace · validation before test · no external model calls")
mode=st.sidebar.radio("Workspace",["Model search","Inspect manifest","Modeling examples"])
if mode=="Model search":
    f=st.file_uploader("Numeric CSV",type=["csv"])
    if f:
        try:
            raw=f.getvalue()
            if len(raw)>5_000_000: raise ValueError("CSV exceeds 5 MB")
            reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            cols=reader.fieldnames or []
            if len(cols)<2 or len(set(cols))!=len(cols): raise ValueError("Expected unique column names")
            rows=list(reader)
            if any(None in r or any(v is None for v in r.values()) for r in rows): raise ValueError("Malformed CSV row")
            target=st.selectbox("Target",cols)
            features=st.multiselect("Predictors",[c for c in cols if c!=target])
            train=st.number_input("Training rows",min_value=2,value=max(2,int(len(rows)*.6)))
            val=st.number_input("Validation rows",min_value=2,value=max(2,int(len(rows)*.2)))
            st.caption("Rows must already be in chronological order; predictors must be available before prediction.")
            fingerprint=(hashlib.sha256(raw).hexdigest(),target,tuple(features),int(train),int(val))
            if st.session_state.get("fingerprint")!=fingerprint:
                st.session_state.pop("result",None)
            if st.button("Run model search",disabled=not features):
                result=search([[float(r[c]) for c in features] for r in rows],[float(r[target]) for r in rows],int(train),int(val))
                st.session_state["result"]=result
                st.session_state["fingerprint"]=fingerprint
            if "result" in st.session_state:
                result=st.session_state["result"]
                st.caption("Most recent completed run; rerun after changing inputs.")
                a,b=st.columns(2); a.metric("Test MAE",round(result["test_mae"],4)); b.metric("Baseline MAE",round(result["baseline_mae"],4))
                st.dataframe(result["validation"]); st.line_chart({"Observed":result["actual"],"Selected model":result["predictions"],"Mean baseline":result["baseline_predictions"]})
                st.download_button("Export results",json.dumps(result,indent=2),"results.json","application/json")
        except (ValueError,TypeError,KeyError,UnicodeError) as exc: st.error(str(exc))
elif mode=="Inspect manifest":
    f=st.file_uploader("Run manifest",type=["json"])
    if f:
        try:
            m=json.loads(f.getvalue()); st.warning("Manifest preview only; use pipeline audit to verify artifact checksums.")
            st.write(m["status"]); st.dataframe([dict(task=k,**v) for k,v in m["tasks"].items()])
        except (ValueError,TypeError,KeyError) as exc: st.error(str(exc))

else:
    from pathlib import Path
    import tempfile
    import zipfile
    from scripts.pipeline import run, audit
    from scripts.contest_report import build
    plan=Path(__file__).resolve().parent/"examples"/"modeling_expansion.json"
    outline_path=plan.with_name("modeling_expansion_outline.json")
    st.caption("Edit bounded numeric models, execute an isolated local workspace, and export audited results. No external model calls.")
    plan_text=st.text_area("Typed plan (JSON)",plan.read_text(),height=350)
    outline_text=st.text_area("Optional manuscript outline (JSON)",outline_path.read_text(),height=200)
    fingerprint=hashlib.sha256((plan_text+"\0"+outline_text).encode()).hexdigest()
    if st.session_state.get("example_fingerprint")!=fingerprint:
        st.session_state.pop("example_results",None)
        st.session_state.pop("example_zip",None)
    if st.button("Run and package"):
        try:
            if len(plan_text)>100000 or len(outline_text)>100000:
                raise ValueError("Input exceeds 100 KB")
            spec=json.loads(plan_text)
            outline=json.loads(outline_text)
            allowed={"nonlinear","reasoning","lunar","fan_votes","battery","lp_certificate","decision","solver"}
            if not isinstance(spec.get("tasks"),list) or not 1<=len(spec["tasks"])<=10 or any(t.get("kind") not in allowed or "csv" in t for t in spec["tasks"]):
                raise ValueError("Workspace allows 1–10 bounded numeric tasks, without external files")
            with tempfile.TemporaryDirectory() as root:
                root=Path(root); input_path=root/"plan.json"; input_path.write_text(plan_text)
                out=root/"run"
                run(input_path,out)
                m=audit(out)
                results={k:json.loads((out/v["file"]).read_text()) for k,v in m["tasks"].items()}
                delivery=build(out,outline,root/"paper",compile_pdf=False)
                archive=io.BytesIO()
                with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                    for folder in (out,root/"paper"):
                        for p in sorted(folder.iterdir()):
                            if p.is_file(): z.write(p,p.relative_to(root))
                st.session_state["example_results"]={"manifest":m,"tasks":results,"delivery":delivery}
                st.session_state["example_zip"]=archive.getvalue()
                st.session_state["example_fingerprint"]=fingerprint
        except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError) as exc:
            st.error(str(exc))
    if "example_results" in st.session_state:
        result=st.session_state["example_results"]
        st.write("Execution:",result["manifest"]["status"],"· Manuscript:",result["delivery"]["status"])
        for key,value in result["tasks"].items():
            with st.expander(key,expanded=True): st.json(value)
        st.download_button("Export audited run and LaTeX source",st.session_state["example_zip"],"simode-workspace.zip","application/zip")
