# Modeling workspace

Install the optional UI with `pip install -r requirements-studio.txt`, then run `streamlit run studio.py --server.address 127.0.0.1`.

The workspace searches six numeric regression candidates using a chronological validation split, refits the selected candidate on training plus validation, and reports a held-out comparison with a mean baseline. No external model is called. This is a bounded search, not arbitrary autonomous algorithm discovery.

For a contest manuscript draft, call `scripts.contest_report.build(run, outline, output)`. Supply nonempty problem, assumptions, notation, derivation, limitations and references strings and a questions mapping from question text to pipeline task IDs. The draft records blocked questions and artifact hashes. It does not verify user-supplied citations, generate original derivations or certify compilation.

For the 2024 C tennis component, use `python -m benchmarks.contest_replay MANIFEST DATA_ROOT` with case=2024-C-tennis, data (relative filename), sha256 (trusted original dataset digest), and held_out (match IDs). Original attachments must be provided separately. This replay does not score the complete contest.
