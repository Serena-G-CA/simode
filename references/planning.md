# Task planning

From the repository root:

```sh
python -m scripts.plan propose problem.pdf plan.json --data data.csv
python -m scripts.plan audit plan.json
```

Review source excerpts against the entire problem, including unnumbered requirements and continuations. The proposal engine uses explicit markers and bilingual keyword matching, not a language model. It may miss questions or misclassify administrative instructions. Candidate methods are suggestions, not selections.

Edit each task to specify selected_method, baseline, validation, assumptions, required_fields (objects with file, sheet, column), and depends_on (task IDs). For CSV use sheet "CSV". For a genuinely data-free task set data_required to false. Review units, provenance and split design manually. The audit checks column availability and dependency structure, not semantic correctness or solver success. A ready task still requires execution and numerical validation. Duplicate headers are treated as ambiguous. No task is marked solved by this command.
