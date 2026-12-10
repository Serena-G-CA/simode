# Method retrieval and compositional modeling

The method library contains 30 curated cards. Cards distinguish registered executable components from guidance-only methods; lexical retrieval is a starting point, not an applicability proof.

    python -m scripts.modeling_library "integer scheduling under capacity constraints"

The regression search builds a tree of typed feature expressions rather than selecting only among fixed model families. Each node adds or replaces one term, and ridge fits the resulting features. Operations include linear, square, absolute, log-absolute, hinge, sine, cosine and pairwise products. Transformations and ridge normalization use only fitting rows. The offline policy explores single features before branching from validation-ranked nodes. Optional external proposals receive validation summaries, not raw rows or calibration/test outcomes; obtain consent first.

    python -m scripts.experiment_tree DATA.csv results.json --target y --features x1 x2 --train 70 --validation 30 --calibration 30 --budget 64

All predictors must be available at prediction time. Row order must be chronological. Freeze the split and budget before fitting. A separate calibration split yields descriptive residual intervals; no future coverage guarantee. The typed grammar cannot execute arbitrary generated code or discover unrestricted mathematical expressions.

Pipeline task kind: experiment_tree, with csv, target, features, train, validation, calibration, budget and optional coverage. Existing pipeline artifact checksums, resume and report generation apply.

Independent scoring: keep answer CSV (id,actual) outside the candidate workspace, freeze its SHA-256, and request prediction CSVs (id,prediction) from each candidate with identical inputs and budgets. Then run:

    python -m benchmarks.heldout answer.csv a.csv b.csv --answer-sha256 HASH

The scorer validates exact ID coverage and reports MAE/RMSE plus hashes. It does not enforce isolation, compute API cost, evaluate paper quality or provide an MM-Bench/TB-MathModeling integration. External comparison remains unmeasured.

Design references: [LLM-MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent), [AI Scientist v2](https://github.com/SakanaAI/AI-Scientist-v2). The implementation is independent and does not claim performance parity.

## Search policy and workspace

The default `balanced_v2` policy first explores a bounded linear path, then spreads the remaining budget over individual transforms and strong frontier nodes. Every evaluated or rejected proposal is charged to the same attempt budget. The 16-term limit accommodates full linear models for up to 16 predictors when the budget permits. The original `legacy_v1` policy is retained for the frozen public sunspot replay; that result is not a new held-out evaluation. Optional external proposals are still bounded and are not automatically validated for scientific relevance. Studio includes local compositional search and method-card retrieval. Runtime includes retrieved cards as advisory context; human review remains mandatory.

The optional Streamlit smoke checks exercise the local page routes and method-card lookup in CI. They do not establish browser usability or full interactive end-to-end coverage.
