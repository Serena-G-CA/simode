# External contest feedback

The 2023 MCM C Wordle component is an independent lightweight model using public official data from [TB-MathModel](https://github.com/wxj630/terminal-bench-math-modeling/tree/f4ea69de420aff2a9b5cff92c5d76f953b171650/tasks/MCM/mcm-2023-c-wordle). We use its original local numeric scorer at the pinned commit, not copied code. The task is public and not an uncontaminated blind test.

The candidate stage downloads only the official spreadsheet from the pinned upstream repository, normalizes rounded seven-bin distributions, rejects invalid observations, sorts dates, then compares a mean baseline and six ridge compositional models on chronological validation. Selection is frozen before test; the chosen specification and baseline refit on development rows only. Future EERIE distribution is a component prediction, not a full contest solution. The later verifier job downloads the frozen artifacts and the upstream local scorer/config; reports original raw panel, B-Eval and BO-Eval values and matched field coverage, plus a baseline-relative difference. The scorer is not used to select the model. This is local numeric rescoring, **not** a full Harbor run or Multi-O score. Do not use feedback to tune this same public benchmark and then claim independent improvement.

```bash
python -m benchmarks.tb_wordle official.xlsx results/wordle
# In a separate trusted verifier environment:
python -m benchmarks.tb_rescore local_scoring.py score_config.json results/wordle scores.json
```

For full TB-MathModel evaluation use the original Harbor environment, verifier and resource limits, same model and budgets with and without SIMODE, multiple independent seeds, and hold out entire tasks for future tests. No reference values or paper reproductions are included here. The 18-task suite has not been executed.

## Feedback gate

Record the sign of the held-out distribution loss improvement and the sign of the upstream paper-panel improvement separately. Opposite signs produce `evaluation_disagreement`, not a general model-quality pass. This is a diagnostic rather than proof of the cause; archive the result and preregister target-aligned metrics on a new task. The frozen candidate specification is unchanged after scoring.
