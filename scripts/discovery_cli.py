"""Small CLI for symbolic discovery and Pareto optimization."""
import argparse
import json
from pathlib import Path
from scripts.symbolic_search import search
from scripts.pareto import biobjective

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["symbolic","pareto"])
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    spec=json.loads(a.input.read_text())
    result=search(**spec) if a.kind=="symbolic" else biobjective(spec)
    with a.output.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,allow_nan=False)

if __name__=="__main__":
    main()
