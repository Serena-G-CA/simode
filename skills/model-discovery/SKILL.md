---
name: simode-model-discovery
description: Source-grounded model formulation, structured solver composition, validation-driven proposal trees, independent numerical scoring, and evidence-gated modeling delivery.
---

# Verified model discovery

Use this extension alongside the root SIMODE skill. Do not replace the numerical audit or claim complete contest performance.

1. Extract every substantive question from the original brief, including implicit dependencies and unnumbered requirements. Quote its source, record units, known data, unknowns and modeling assumptions. Use a separate reviewer to check coverage; if unavailable, label it self-review.
2. Freeze the public problem contract and independently authored numerical checks before proposing models. Include a simple justified baseline, multiple validation scenarios and disjoint holdout scenarios. Keep oracle values and holdout data out of proposer inputs. If a meaningful external scoring protocol cannot be defined, use the root workflow and mark the scoring gap.
3. Compare structurally distinct models using method cards from the existing library. Prefer mechanism-driven, statistical or hybrid structures justified by the brief over keyword routing. Explicitly identify missing parameters rather than invent them.
4. Build typed solver graphs in which each required subtask has a source quote, rationale, assumption ledger and solver spec. Bind actual upstream results with the dataflow reference syntax rather than copying numbers. Run the verified discovery loop in `scripts/modeling_loop.py`. A fixed budget controls drafting, repair and improvement; choose only by validation score, then evaluate the frozen selection and baseline on holdout once.
5. Check numerical feasibility, physical assumptions, sensitivity, uncertainty and semantic fidelity independently. Numeric oracle agreement is insufficient to establish correctness. Failed checks must block claims or be labeled unresolved. Never inspect holdout outcomes to select or retry a model within the same benchmark.
6. Use the existing audited manuscript workflow for delivery. Pass only actual results and checked sources to the writer; use optional SIMPLTX and PaperFig separately if installed and requested. They are not bundled runtime dependencies. Review every conclusion against the numerical artifacts and current contest rules.

Read `references/model_discovery.md` for the executable contract and `references/scientific_models.md` when uncertainty or nonlinear dynamics are material. For robustness, justify scenario coverage; for dynamics, justify equations, units and initial conditions. Neither numerical checking nor sampled invariants establish scientific validity.
