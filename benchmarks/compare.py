"""Score two anonymous one-step prediction files against one frozen answer key."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np


def column(path, field):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if fields.count("time") != 1 or fields.count(field) != 1:
            raise ValueError(f"{path}: expected unique time and {field} columns")
        data = {}
        for row in reader:
            key, value = float(row["time"]), float(row[field])
            if not np.isfinite([key, value]).all() or key in data:
                raise ValueError(f"{path}: nonfinite value or duplicate time")
            data[key] = value
    if not data:
        raise ValueError(f"{path}: empty input")
    return data


def compare(truth, candidates):
    result = {}
    times = sorted(truth)
    for label, forecast in candidates.items():
        if forecast.keys() != truth.keys():
            raise ValueError(f"{label}: forecast times do not match the answer key")
        errors = np.array([forecast[t] - truth[t] for t in times])
        result[label] = {"mae": np.abs(errors).mean(), "rmse": np.sqrt(np.mean(errors**2))}
    return {"observations": len(times), "scores": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("truth", "a", "b"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(column(args.truth, "actual"),
                             {name: column(path, "prediction")
                              for name, path in [("A", args.a), ("B", args.b)]}),
                     indent=2, allow_nan=False))
