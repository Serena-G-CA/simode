"""Illustrative 2026 MCM A component: continuous state-of-charge dynamics."""
import argparse
import json
import math
from pathlib import Path

def simulate(capacity_wh, power_w, initial_soc=1.0):
    if not all(math.isfinite(v) for v in (capacity_wh,power_w,initial_soc)) or not (capacity_wh>0 and power_w>0 and 0<initial_soc<=1):
        raise ValueError("Positive capacity, power and initial charge required")
    # dSOC/dt = -P/E, t in hours; constant-power idealization.
    return capacity_wh*initial_soc/power_w

def example():
    capacity=15.0
    return dict(scope="Illustrative assumptions, not measured smartphone data",
        capacity_wh=capacity,scenarios=[dict(power_w=p,hours=simulate(capacity,p)) for p in (1,2,3,5)],
        limitations=["Constant power","No thermal or battery-aging effects","No empirical calibration"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    with a.output.open("x",encoding="utf-8") as out: json.dump(example(),out,indent=2,allow_nan=False)
