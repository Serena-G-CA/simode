"""Compare one-step forecasting methods on a regular numeric time index."""
import argparse
import csv
import hashlib
import io
import json
import tempfile
from pathlib import Path

import numpy as np


def read_series(raw, time, target):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields = reader.fieldnames or []
    if time == target or fields.count(time) != 1 or fields.count(target) != 1:
        raise ValueError("Select two distinct, uniquely named CSV columns")
    rows = [(float(row[time]), float(row[target])) for row in reader]
    if len(rows) < 2 or not np.isfinite(rows).all():
        raise ValueError("Expected finite observations on a regular numeric index")
    times, values = np.asarray(rows).T
    steps = np.diff(times)
    if np.any(steps <= 0) or not np.allclose(steps, steps[0], atol=0, rtol=1e-8):
        raise ValueError("Time index must increase at a constant interval")
    return times, values


def predict(history, method, lag):
    if method == "persistence":
        return history[-1]
    if method == "seasonal":
        return history[-lag]
    windows = np.lib.stride_tricks.sliding_window_view(history, lag + 1)
    design = np.column_stack((np.ones(len(windows)), windows[:, :-1]))
    coefficients = np.linalg.lstsq(design, windows[:, -1], rcond=None)[0]
    return coefficients[0] + history[-lag:] @ coefficients[1:]


def evaluate(times, values, lag, validation, test):
    train = len(values) - validation - test
    if min(lag, validation, test) < 1 or train < 2 * lag + 1:
        raise ValueError("Use positive windows and at least 2*lag+1 initial training rows")
    scores = {}
    methods = ("persistence", "seasonal", "autoregression")
    for method in methods:
        errors = [predict(values[:i], method, lag) - values[i]
                  for i in range(train, train + validation)]
        scores[method] = float(np.mean(np.abs(errors)))
    winner = min(scores, key=scores.get)
    rows = []
    for i in range(train + validation, len(values)):
        rows.append(dict(time=times[i], actual=values[i],
                         prediction=predict(values[:i], winner, lag), baseline=values[i-1]))
    metrics = {}
    for field in ("prediction", "baseline"):
        errors = np.array([row[field] - row["actual"] for row in rows])
        metrics[field] = dict(mae=np.abs(errors).mean(), rmse=np.sqrt(np.mean(errors**2)))
    return dict(selected=winner, validation_mae=scores, test_metrics=metrics,
                initial_training=train, validation=validation, test=test, lag=lag,
                first_test_time=rows[0]["time"], last_test_time=rows[-1]["time"]), rows


def write_report(folder, result):
    metrics = result["test_metrics"]
    table = "\n".join(f"{name} & {score:.4f}" + r" \\"
                      for name, score in result["validation_mae"].items())
    body = r"""\documentclass{article}
\begin{document}
\section*{Rolling one-step forecast evaluation}
The initial training window contains TRAIN observations. Each model sees only
observations available before its forecast. The seasonal and autoregressive
models use lag LAG. The lowest mean absolute error over VALID validation
origins determines the selected model. Ties use the listed order.
\begin{center}\begin{tabular}{lr}
Method & Validation MAE \\ \hline
TABLE
\end{tabular}\end{center}
Selected model: WINNER. Over TEST subsequent origins, its MAE was MAEVAL
and its RMSE was RMSEVAL. The persistence baseline had MAE BASEVAL.
Errors are in target units. This evaluation assumes each realized observation
is available before the next prediction. It measures one-step performance
on this interval only.
\end{document}
"""
    for key, value in {"TRAIN": result["initial_training"], "LAG": result["lag"],
                       "VALID": result["validation"], "TABLE": table,
                       "WINNER": result["selected"], "TEST": result["test"],
                       "MAEVAL": f"{metrics['prediction']['mae']:.4f}",
                       "RMSEVAL": f"{metrics['prediction']['rmse']:.4f}",
                       "BASEVAL": f"{metrics['baseline']['mae']:.4f}"}.items():
        body = body.replace(key, str(value))
    (folder / "report.tex").write_text(body, encoding="utf-8")


def write_pdf(folder, result, rows):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(8.3, 6.0), layout="constrained")
    chart, summary = fig.subplots(2, 1, gridspec_kw={"height_ratios": [3, 1]})
    times = [row["time"] for row in rows]
    for field, color in (("actual", "#222222"), ("prediction", "#1d607e"),
                         ("baseline", "#b87d43")):
        chart.plot(times, [row[field] for row in rows], label=field, color=color)
    chart.legend(frameon=False)
    chart.set(xlabel=result["time_column"], ylabel=result["target_column"],
              title="Held-out one-step forecasts")
    metrics = result["test_metrics"]
    summary.axis("off")
    summary.text(0, 0.95,
                 f"Selected model: {result['selected']} (lag {result['lag']})\n"
                 f"Training / validation / test: {result['initial_training']} / "
                 f"{result['validation']} / {result['test']} observations\n"
                 f"Test MAE: {metrics['prediction']['mae']:.4f}    "
                 f"Persistence MAE: {metrics['baseline']['mae']:.4f}\n"
                 "Each forecast uses only observations preceding its target.",
                 va="top", linespacing=1.6)
    fig.savefig(folder / "report.pdf")


def write_word(folder, result, rows):
    from docx import Document

    doc = Document()
    doc.add_heading("One-step forecast evaluation", 0)
    doc.add_paragraph(f"Target: {result['target_column']}. Initial training: "
                      f"{result['initial_training']} observations. Validation: "
                      f"{result['validation']}. Held-out evaluation: {result['test']}.")
    doc.add_heading("Model selection", 1)
    doc.add_paragraph(f"Validation selected {result['selected']} by mean absolute error. "
                      f"Seasonal and autoregressive candidates used lag {result['lag']}.")
    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"
    for name, value in [("Method", "Validation MAE"), *result["validation_mae"].items()]:
        cells = table.add_row().cells
        cells[0].text, cells[1].text = name, str(value)
    doc.add_heading("Held-out results", 1)
    for label, values in result["test_metrics"].items():
        doc.add_paragraph(f"{label}: MAE {values['mae']:.4f}, RMSE {values['rmse']:.4f}.")
    doc.add_paragraph(f"The interval runs from {rows[0]['time']:g} to {rows[-1]['time']:g}. "
                      "Each forecast uses earlier observations, including earlier test outcomes. "
                      "Performance at longer horizons requires a separate evaluation.")
    doc.add_paragraph(f"Input SHA-256: {result['input_sha256']}")
    doc.save(folder / "report.docx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("output", type=Path)
    for name in ("time", "target"):
        parser.add_argument("--" + name, required=True)
    for name in ("lag", "validation", "test"):
        parser.add_argument("--" + name, type=int, required=True)
    parser.add_argument("--pdf", action="store_true", help="Render a forecast figure and metrics as PDF")
    parser.add_argument("--docx", action="store_true", help="Export an editable evaluation report")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    raw = args.csv.read_bytes()
    times, values = read_series(raw, args.time, args.target)
    result, rows = evaluate(times, values, args.lag, args.validation, args.test)
    result.update(input_sha256=hashlib.sha256(raw).hexdigest(), numpy=np.__version__,
                  time_column=args.time, target_column=args.target)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        folder = Path(temp) / "run"
        folder.mkdir()
        (folder / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False))
        with (folder / "predictions.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        write_report(folder, result)
        if args.pdf:
            write_pdf(folder, result, rows)
        if args.docx:
            write_word(folder, result, rows)
        folder.rename(args.output)


if __name__ == "__main__":
    main()
