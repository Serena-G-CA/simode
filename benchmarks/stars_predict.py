"""Season-held-out conditional elimination model for 2026 MCM C.

Models recorded eliminations given the active roster and current/past scores;
not actual audience votes or a forecast of whether elimination occurs.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from scipy.stats import rankdata


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not {"season", "celebrity_name", "results"} <= set(fields):
        raise ValueError("Invalid CSV schema")
    columns = defaultdict(list)
    for field in fields:
        m = re.fullmatch(r"week(\d+)_judge\d+_score", field)
        if m:
            columns[int(m[1])].append(field)
    if not columns:
        raise ValueError("Missing weekly scores")
    seen, seasons, groups = set(), set(), defaultdict(list)
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("Malformed row")
        s, name = int(row["season"]), row["celebrity_name"].strip()
        if not 1 <= s <= 34 or not name or (s, name) in seen:
            raise ValueError("Invalid contestant")
        seen.add((s, name))
        seasons.add(s)
        elim = re.fullmatch(r"Eliminated Week (\d+)", row["results"].strip())
        history = []
        for week, cols in sorted(columns.items()):
            scores = []
            for col in cols:
                value = row[col].strip()
                if value.upper() in ("", "NA", "N/A"):
                    continue
                v = float(value)
                if not math.isfinite(v) or v < 0:
                    raise ValueError("Invalid score")
                if v > 0:
                    scores.append(v)
            if not scores:
                continue
            current = float(np.mean(scores))
            previous = history[-1] if history else current
            past = float(np.mean(history)) if history else current
            # No future scores, placements, or outcome-derived features.
            groups[s, week].append((name, current, past, current - previous,
                                    bool(elim and int(elim[1]) == week)))
            history.append(current)
    events, skipped = [], defaultdict(int)
    for (s, w), rows in sorted(groups.items()):
        rows.sort(key=lambda x: x[0])
        y = [i for i, row in enumerate(rows) if row[4]]
        if len(y) != 1 or len(rows) < 2:
            skipped[s] += 1
            continue
        x = np.asarray([row[1:4] for row in rows])
        # Center within each active roster; features stay on a fixed scale.
        centered = (x - x.mean(axis=0)) / 10
        ranks = (rankdata(x[:, 0], method="average") - 1) / (len(rows) - 1)
        features = np.column_stack([centered, ranks - .5])
        events.append((s, w, [row[0] for row in rows], features, y[0]))
    return events, seasons, dict(skipped)


def probabilities(x, beta):
    logits = x @ beta
    return np.exp(logits - logsumexp(logits))


def fit(events, penalty, width):
    if not events or penalty <= 0:
        raise ValueError("Need training events and positive regularization")
    def objective(beta):
        cost = penalty * float(beta @ beta) / 2
        grad = penalty * beta
        for _, _, _, x, y in events:
            a = x[:, :width]
            z = a @ beta
            p = probabilities(a, beta)
            cost += (logsumexp(z) - z[y]) / len(events)
            grad = grad + (p @ a - a[y]) / len(events)
        return cost, grad
    r = minimize(objective, np.zeros(width), jac=True, method="L-BFGS-B")
    if not r.success or not np.isfinite(r.x).all():
        raise ValueError("Conditional likelihood fit failed")
    return r.x


def evaluate_events(events, predictor, include_rows=False):
    if not events:
        raise ValueError("No eligible events in split")
    records = []
    for s, w, names, x, y in events:
        p = np.asarray(predictor(x), float)
        if p.shape != (len(names),) or not np.isfinite(p).all() or np.any(p < 0) or not np.isclose(p.sum(), 1):
            raise ValueError("Invalid probability vector")
        ties = np.flatnonzero(np.isclose(p, p.max(), rtol=1e-10, atol=1e-12))
        actual = np.zeros(len(p))
        actual[y] = 1
        records.append(dict(season=s, week=w, log_loss=-math.log(max(float(p[y]), 1e-15)),
                            brier=float(np.sum((p - actual)**2)),
                            top1=float(y in ties)/len(ties),
                            contestants=names, probabilities=p.tolist(), eliminated=names[y]))
    summary = {k: float(np.mean([r[k] for r in records])) for k in ("log_loss", "brier", "top1")}
    summary["events"] = len(records)
    if include_rows:
        summary["weeks"] = records
    return summary


def evaluate(raw, train_end=24, validation_end=29, require_full=True):
    if not 1 <= train_end < validation_end < 34:
        raise ValueError("Invalid chronological split")
    events, seasons, skipped = parse(raw)
    if require_full and seasons != set(range(1, 35)):
        raise ValueError("Official replay requires all 34 seasons")
    train = [e for e in events if e[0] <= train_end]
    val = [e for e in events if train_end < e[0] <= validation_end]
    test = [e for e in events if e[0] > validation_end]
    if not all((train, val, test)):
        raise ValueError("Each split needs eligible events")
    candidates = []
    # Same validation budget per feature family. Test labels cannot affect selection.
    for width in (1, 4):
        for penalty in (.001, .01, .1, 1.):
            beta = fit(train, penalty, width)
            metrics = evaluate_events(val, lambda x: probabilities(x[:, :width], beta))
            candidates.append(dict(width=width, penalty=penalty, validation=metrics))
    winners = {}
    for width in (1, 4):
        winners[width] = min((c for c in candidates if c["width"] == width),
                             key=lambda c: c["validation"]["log_loss"])
    # Freeze both model families before accessing test outcomes.
    fitted = {width: fit(train + val, c["penalty"], width) for width, c in winners.items()}
    models = {}
    for width, label in ((1, "current_score"), (4, "score_history")):
        beta = fitted[width]
        models[label] = dict(selected=winners[width], coefficients=beta.tolist(),
                             test=evaluate_events(test, lambda x: probabilities(x[:, :width], beta), True))
    models["uniform"] = dict(test=evaluate_events(test, lambda x: np.full(len(x), 1/len(x)), True))
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(),
                seasons_present=sorted(seasons), split=dict(train_end=train_end, validation_end=validation_end),
                event_counts=dict(train=len(train), validation=len(val), test=len(test)),
                skipped_by_season=skipped, candidates=candidates, models=models,
                scope="Conditional single recorded elimination prediction with known active roster and current scores. Excludes other weeks; season rule shifts and returning contestants limit generalization. No audience-vote truth or causal claim.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = evaluate(a.csv.read_bytes())
    with a.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
