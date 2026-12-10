"""Frozen, offline contest-component replay with verified source bytes."""
import argparse
import hashlib
import json
from pathlib import Path
from benchmarks.tennis import evaluate

def replay(manifest, root):
    root=Path(root).resolve()
    path=(root/manifest["data"]).resolve()
    if not path.is_relative_to(root): raise ValueError("Data path escapes root")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest["sha256"]: raise ValueError("Dataset checksum mismatch")
    if manifest["case"]!="2024-C-tennis": raise ValueError("Unsupported case")
    result=evaluate(raw,set(manifest["held_out"]))
    return dict(case=manifest["case"],scope="Component replay, not full contest score",result=result)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path); p.add_argument("root",type=Path)
    a=p.parse_args()
    print(json.dumps(replay(json.loads(a.manifest.read_text()),a.root),indent=2))
