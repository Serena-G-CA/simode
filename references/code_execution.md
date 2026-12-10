# Generated-code experiments

Inspired by MM-Agent's iterative computational solver and AI Scientist v2's bounded debug branches, SIMODE now provides an opt-in regression code experiment loop. This is an independent implementation; no upstream source code or licensed contest datasets are copied.

The trusted host retains the validation and test labels and computes MAE itself. A proposal contains Python source implementing predict(train_x, train_y, query_x). A fresh Docker container gets only fitting rows and unlabeled query features via stdin. A failed execution produces a bounded error code; the next proposal can repair the source. Every attempt counts toward the budget. The best validation candidate is frozen, then refit on training plus validation rows and evaluated exactly once on the test features. No repair after test.

Use a trusted local Docker image (for example, an image derived from Python with NumPy and SciPy installed). The runner resolves its local image ID and never pulls during execution. It disables network access, mounts no host folders, uses a read-only root and non-root user, drops capabilities, and limits memory, CPU, processes, output and elapsed time. It never falls back to local execution. Docker is not a perfect isolation boundary; use a dedicated disposable machine for untrusted code, a trusted daemon and image, and review the generated source. Do not expose sensitive inputs or credentials. The model receives source and validation summaries; these may contain sensitive information. Explicit opt-in is required.

    python -m scripts.code_agent DATA.csv runs/code --target y --features x1 x2 --train 100 --validation 30 --budget 4 --image YOUR_LOCAL_IMAGE --allow-external-model

Configure the builder endpoint as in references/runtime.md. Candidate code, attempt records, frozen selection and final predictions are archived. The budget counts proposals, not API retries or tokens. This regression interface requires finite numeric inputs and preinstalled dependencies. Other supported domains share the runtime; see [scientific execution](scientific_execution.md). Neither establishes scientific validity, full contest performance or a security guarantee.

CI runs real Docker smoke checks using scripted proposals, not a paid model. They exercise repair, resource boundaries and timeout. External model performance remains unmeasured.

References: [MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent), [AI Scientist v2](https://github.com/SakanaAI/AI-Scientist-v2), [TB-MathModeling](https://github.com/wxj630/terminal-bench-math-modeling).
