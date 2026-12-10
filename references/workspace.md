# Modeling workspace

Install the optional UI with `pip install -r requirements-studio.txt`, then run `streamlit run studio.py --server.address 127.0.0.1`.

The workspace searches six numeric regression candidates using a chronological validation split, refits the selected candidate on training plus validation, and reports a held-out comparison with a mean baseline. No external model is called. This is a bounded search, not arbitrary autonomous algorithm discovery.

For a contest manuscript draft, call `scripts.contest_report.build(run, outline, output)`. Supply nonempty problem, assumptions, notation, derivation, limitations and references strings and a questions mapping from question text to pipeline task IDs. The draft records blocked questions and artifact hashes. It does not verify user-supplied citations, generate original derivations or certify compilation.

For 2026 MCM C, download the original CSV from [COMAP](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/) and run `python -m benchmarks.stars CSV --output stars.json`. The baseline uses only contemporaneous judge scores, with seasons 30–34 held out by default. It does not recover fan votes. For checksum replay use a manifest with case=2026-C-stars, data, sha256 verified against your original local file, and held_out season numbers. For 2026 MCM A use `python -m examples.mcm2026_a --output battery.json`; parameters are illustrative, not measurements.

For full-brief intake, the contest catalog separates local relative paths (`brief`, `data`) from external references (`source_url`, `data_urls`). Download the official files into the indicated paths under DATA_ROOT before running `python -m benchmarks.suite benchmarks/contest_manifest.json DATA_ROOT`. No network download is performed by the suite.
