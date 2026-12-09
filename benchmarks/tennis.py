"""MCM 2024 C case study: does the last point help predict the next?"""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from pathlib import Path


def evaluate(raw, held_out):
    matches = defaultdict(dict)
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        match = row["match_id"]
        point, server, winner = (int(row[k]) for k in ("point_no", "server", "point_victor"))
        if not match or point < 1 or point in matches[match] or {server, winner} - {1, 2}:
            raise ValueError("Invalid or duplicated point")
        matches[match][point] = (server, winner)
    if not held_out or not set(held_out) < matches.keys():
        raise ValueError("Name at least one existing test match and leave training matches")
    # Orient both outcomes relative to the CURRENT server so player labels are arbitrary.
    training = defaultdict(list)
    test = []
    for match, points in sorted(matches.items()):
        previous = None
        for number in range(1, len(points) + 1):
            if number not in points:
                raise ValueError(f"Nonconsecutive points in {match}")
            server, winner = points[number]
            state = "opening" if previous is None else str(server == previous)
            outcome = int(server == winner)
            if match in held_out:
                test.append((match, state, outcome))
            else:
                training[state].append(outcome)
            previous = winner
    def probability(observations):
        return (1 + sum(observations)) / (2 + len(observations))
    baseline = probability([y for group in training.values() for y in group])
    losses = defaultdict(lambda: [[], []])
    for match, state, outcome in test:
        extra = probability(training[state]) if training[state] else baseline
        for bucket, p in zip(losses[match], [baseline, extra]):
            bucket.append(-math.log(p if outcome else 1-p))
    def scores(groups):
        return {name: sum(values) / len(values)
                for name, values in zip(("server_only", "server_and_previous_point"), groups)}
    pooled = [[v for pair in losses.values() for v in pair[i]] for i in (0, 1)]
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(), train_matches=len(matches)-len(losses),
                test_matches=len(losses), test_points=len(test), pooled_log_loss=scores(pooled),
                per_match={m: scores(pair) for m, pair in losses.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--held-out", nargs="+", required=True)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.csv.read_bytes(), set(args.held_out)), indent=2))
