"""Deterministic vector plots from audited numerical artifacts."""
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure

def prediction_figure(result,destination):
    destination=Path(destination)
    y=np.asarray(result["actual"],float)
    p=np.asarray(result["predictions"],float)
    b=np.asarray(result["baseline_predictions"],float)
    if y.ndim!=1 or not len(y) or y.shape!=p.shape or y.shape!=b.shape or not np.isfinite([y,p,b]).all():
        raise ValueError("Invalid prediction artifact")
    fig=Figure(figsize=(7,3.1),layout="constrained")
    ax=fig.subplots()
    ax.plot(y,label="Observed",color="#333333",lw=1.5)
    ax.plot(p,label="Selected",color="#326B87",lw=1.4)
    ax.plot(b,label="Baseline",color="#B47F4E",lw=1.1,ls="--")
    ax.set(xlabel="Held-out observation",ylabel="Target")
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(frameon=False,ncol=3,fontsize=8)
    fig.savefig(destination)
    return destination
