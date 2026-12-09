"""Replay the documented experiment on a checksum-pinned public series."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request

URL = ("https://raw.githubusercontent.com/statsmodels/statsmodels/v0.14.4/"
       "statsmodels/datasets/sunspots/sunspots.csv")
SHA256 = "f67889b1d9002cd5227f0e0ef54e35b419cdd85a31279adef6f73fb41e5c0a9b"
ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--csv", type=Path, help="Use a local copy for offline replay")
    args = parser.parse_args()
    if args.csv:
        raw = args.csv.read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=30) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected data checksum")
    with tempfile.TemporaryDirectory() as work:
        csv_path = Path(work) / "sunspots.csv"
        csv_path.write_bytes(raw)
        subprocess.run([sys.executable, str(ROOT / "scripts/forecast.py"),
                        str(csv_path), str(args.output), "--time", "YEAR",
                        "--target", "SUNACTIVITY", "--lag", "11",
                        "--validation", "55", "--test", "55", "--pdf"], check=True)
    metrics = json.loads((args.output / "metrics.json").read_text())
    if (metrics["selected"] != "autoregression" or
            abs(metrics["test_metrics"]["prediction"]["mae"] - 14.7108521) > 1e-5):
        raise RuntimeError("Reference run differs; inspect the predictions")
    print("Verified sunspots reference run:", args.output)


if __name__ == "__main__":
    main()
