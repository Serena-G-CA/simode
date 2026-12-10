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
    from scripts.pipeline import run, audit
    plan=Path(__file__).resolve().parent/"examples"/"modeling_expansion.json"
    st.caption("Built-in nonlinear, reasoning and contest components; assumptions are illustrative.")
    if st.button("Run audited example"):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"run"
            run(plan,out)
            m=audit(out)
            st.session_state["example_results"]={k:json.loads((out/v["file"]).read_text()) for k,v in m["tasks"].items()}
    if "example_results" in st.session_state:
        for key,value in st.session_state["example_results"].items():
            with st.expander(key,expanded=True): st.json(value)
        st.download_button("Export example results",json.dumps(st.session_state["example_results"],indent=2),"modeling-results.json","application/json")
